
"""Application facade connecting the GUI to backend services."""

from database import DATABASE_PATH
from init_db import initialize_database
from medicine import OrdinaryMedicine, ControlledMedicine
from repositories import MedicineRepository, BranchRepository
from inventory import InventoryService


class Pharmacy:

    def __init__(self, database_path=DATABASE_PATH):
        self.database_path = database_path

        initialize_database(database_path)

        self.medicines = MedicineRepository(database_path)
        self.branches = BranchRepository(database_path)
        self.inventory = InventoryService(database_path)

    # Medicine operations

    def add_medicine(self, medicine):
        self.medicines.add_medicine(
            medicine.medicine_code,
            medicine.name,
            medicine.unit_price,
            medicine.reorder_level,
            medicine.medicine_type
        )

    def list_medicines(self):
        medicines = []

        for record in self.medicines.get_all_medicines():

            medicine_class = (
                ControlledMedicine
                if record["medicine_type"] == "controlled"
                else OrdinaryMedicine
            )

            medicine = medicine_class(
                medicine_code=record["medicine_code"],
                name=record["name"],
                unit_price=record["unit_price"],
                reorder_level=record["reorder_level"]
            )

            medicines.append(medicine)

        return medicines

    # Branch operations

    def add_branch(self, branch_id, branch_name):
        if not branch_id.strip():
            raise ValueError("Branch ID cannot be empty.")

        if not branch_name.strip():
            raise ValueError("Branch name cannot be empty.")

        self.branches.add_branch(branch_id, branch_name)

    def list_branches(self):
        return [
            branch["branch_id"]
            for branch in self.branches.get_all_branches()
        ]

    # Inventory operations

    def receive_stock(self, branch_id, medicine_code, quantity):
        return self.inventory.receive_stock(
            branch_id,
            medicine_code,
            quantity
        )

    def get_quantity(self, branch_id, medicine_code):
        return self.inventory.get_quantity(
            branch_id,
            medicine_code
        )

    def list_stock(self, branch_id=None):
        return self.inventory.list_stock(branch_id)

    # Prescription operations

    def create_prescription(self, prescription):
        from repositories import PrescriptionRepository
        from prescription import PrescriptionStatus

        if prescription.status != PrescriptionStatus.PENDING:
            raise ValueError("New prescriptions must be pending.")

        repository = PrescriptionRepository(self.database_path)

        repository.save_prescription(
            prescription_id=prescription.prescription_id,
            patient_id=prescription.patient_id,
            branch_id=prescription.branch_id,
            prescriber_code=prescription.prescriber_code,
            status=prescription.status.value,
            lines=[
                (line.medicine_code, line.quantity)
                for line in prescription.lines
            ]
        )

    def list_prescriptions(self):
        from database import connect

        connection = connect(self.database_path)

        try:
            records = connection.execute("""
                SELECT prescription_id,
                       patient_id,
                       branch_id,
                       prescriber_code,
                       status
                FROM Prescriptions
                ORDER BY prescription_id
            """).fetchall()

            return [
                (
                    record["prescription_id"],
                    record["patient_id"],
                    record["branch_id"],
                    record["prescriber_code"] or "",
                    record["status"]
                )
                for record in records
            ]

        finally:
            connection.close()

    # Reporting operations

    def low_stock(self, branch_id=None):
        from database import connect
        from reports import StockRecord, ReportService
        from decimal import Decimal

        connection = connect(self.database_path)

        try:
            rows = connection.execute("""
                SELECT s.branch_id,
                       m.medicine_code,
                       m.name,
                       s.quantity,
                       m.reorder_level,
                       m.unit_price
                FROM Stock AS s
                JOIN Medicines AS m
                    ON s.medicine_code = m.medicine_code
                ORDER BY s.branch_id, m.medicine_code
            """).fetchall()

        finally:
            connection.close()

        records = [
            StockRecord(
                branch=row["branch_id"],
                medicine=row["medicine_code"],
                quantity=row["quantity"],
                reorder_level=row["reorder_level"],
                unit_price=Decimal(str(row["unit_price"]))
            )
            for row in rows
        ]

        report = ReportService(records)

        names = {
            row["medicine_code"]: row["name"]
            for row in rows
        }

        return [
            (
                record.branch,
                record.medicine,
                names[record.medicine],
                record.quantity,
                record.reorder_level
            )
            for record in report.low_stock(branch_id)
        ]

