"""Atomic prescription lifecycle operations using persisted business data."""
from contextlib import contextmanager

from database import DATABASE_PATH, connect
from inventory import InventoryService, positive_quantity
from medicine import ControlledMedicine, OrdinaryMedicine
from prescription import Prescription, PrescriptionLine, PrescriptionStatus, _validate_identifier
from repositories import PrescriptionRepository, AuthorisedPrescriberRepository


class DispensingService:
    def __init__(self, database_path=DATABASE_PATH):
        self.database_path = database_path
        self.prescriptions = PrescriptionRepository(database_path)
        self.prescribers = AuthorisedPrescriberRepository(database_path)
        self.inventory = InventoryService(database_path)

    @contextmanager
    def _transaction(self):
        connection = connect(self.database_path)
        try:
            connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def create_prescription(self, prescription):
        if not isinstance(prescription, Prescription):
            raise TypeError("Expected a Prescription.")
        if prescription.status != PrescriptionStatus.PENDING:
            raise ValueError("New prescriptions must be pending.")
        for line in prescription.lines:
            positive_quantity(line.quantity)
        with self._transaction() as conn:
            for line in prescription.lines:
                self.inventory._validate_pair(prescription.branch_id, line.medicine_code, conn)
            self.prescriptions.save_prescription(
                prescription.prescription_id, prescription.patient_id,
                prescription.branch_id, prescription.prescriber_code,
                prescription.status.value,
                [(line.medicine_code, line.quantity) for line in prescription.lines], conn=conn)
        return prescription

    def get_prescription(self, prescription_id, *, conn=None):
        _validate_identifier(prescription_id, "prescription_id")
        record = self.prescriptions.get_prescription_with_lines(prescription_id, conn=conn)
        if record is None:
            raise ValueError("Prescription does not exist.")
        return Prescription(
            record['prescription_id'], record['patient_id'], record['branch_id'],
            prescriber_code=record['prescriber_code'], status=record['status'],
            lines=[PrescriptionLine(line['medicine_code'], line['quantity'])
                   for line in record['lines']])

    def dispense_prescription(self, prescription_id):
        with self._transaction() as conn:
            prescription = self.get_prescription(prescription_id, conn=conn)
            prescription._require_pending()
            allowed = [row['prescriber_code'] for row in
                       self.prescribers.get_all_prescribers(conn=conn)]
            for line in prescription.lines:
                positive_quantity(line.quantity)
                record = self.inventory.medicines.get_medicine_by_code(line.medicine_code, conn=conn)
                if record is None:
                    raise ValueError("Medicine does not exist.")
                cls = ControlledMedicine if record['medicine_type'] == 'controlled' else OrdinaryMedicine
                medicine = cls(record['medicine_code'], record['name'],
                               record['unit_price'], record['reorder_level'])
                if not medicine.can_dispense(prescription.prescriber_code, allowed):
                    raise ValueError(f"Prescriber is not authorised for {line.medicine_code}.")
                available = self.inventory.get_quantity(prescription.branch_id, line.medicine_code, conn=conn)
                if available < line.quantity:
                    raise ValueError(f"Insufficient stock for {line.medicine_code} at {prescription.branch_id}.")
                self.inventory.deduct_stock(prescription.branch_id, line.medicine_code, line.quantity, conn=conn)
            prescription.mark_dispensed()
            if not self.prescriptions.update_prescription_status(prescription_id, prescription.status.value, conn=conn):
                raise ValueError("Prescription is no longer pending.")
        return prescription

    def cancel_prescription(self, prescription_id):
        with self._transaction() as conn:
            prescription = self.get_prescription(prescription_id, conn=conn)
            prescription.cancel()
            if not self.prescriptions.update_prescription_status(prescription_id, prescription.status.value, conn=conn):
                raise ValueError("Prescription is no longer pending.")
        return prescription
