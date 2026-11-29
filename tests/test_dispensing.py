"""Member 4 - prescription dispensing and transaction tests."""

import unittest

from domain import (
    Branch,
    ControlledMedicine,
    InsufficientStockError,
    InvalidPrescriptionStateError,
    OrdinaryMedicine,
    Prescription,
    PrescriptionStatus,
    UnauthorisedPrescriberError,
)
from dispensing import DispensingService


class DispensingServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = DispensingService(":memory:")
        self.addCleanup(self.service.close)
        self.service.save_medicine(OrdinaryMedicine("MED1", "Medicine 1", 10, 0))
        self.service.save_medicine(OrdinaryMedicine("MED2", "Medicine 2", 20, 0))
        self.service.save_medicine(ControlledMedicine("CTRL", "Controlled", 30, 0))
        self.service.save_branch(Branch("MAIN", "Main branch"))
        self.service.receive_stock("MED1", "MAIN", 8)
        self.service.receive_stock("MED2", "MAIN", 1)
        self.service.receive_stock("CTRL", "MAIN", 4)
        self.service.authorise_prescriber("DR-OK")

    def make_prescription(self, lines, prescriber="DR-OK"):
        prescription = Prescription("PATIENT-1", "MAIN", prescriber)
        for medicine_code, quantity in lines:
            prescription.add_line(medicine_code, quantity)
        return self.service.save_prescription(prescription)

    def test_dispenses_pending_prescription_and_reduces_stock(self):
        prescription = self.make_prescription([("MED1", 3), ("CTRL", 1)])

        result = self.service.dispense_prescription(prescription.id)

        self.assertEqual(result.status, PrescriptionStatus.DISPENSED)
        self.assertEqual(self.service.get_stock("MED1", "MAIN").quantity, 5)
        self.assertEqual(self.service.get_stock("CTRL", "MAIN").quantity, 3)

    def test_failed_multi_line_dispense_rolls_back_all_stock_and_status(self):
        prescription = self.make_prescription([("MED1", 3), ("MED2", 2)])

        with self.assertRaises(InsufficientStockError):
            self.service.dispense_prescription(prescription.id)

        self.assertEqual(self.service.get_stock("MED1", "MAIN").quantity, 8)
        self.assertEqual(self.service.get_stock("MED2", "MAIN").quantity, 1)
        saved = self.service.get_prescription(prescription.id)
        self.assertEqual(saved.status, PrescriptionStatus.PENDING)

    def test_duplicate_dispensing_is_rejected_without_further_stock_change(self):
        prescription = self.make_prescription([("MED1", 2)])
        self.service.dispense_prescription(prescription.id)

        with self.assertRaises(InvalidPrescriptionStateError):
            self.service.dispense_prescription(prescription.id)

        self.assertEqual(self.service.get_stock("MED1", "MAIN").quantity, 6)

    def test_cancelled_prescription_cannot_be_dispensed(self):
        prescription = self.make_prescription([("MED1", 2)])
        self.service.cancel_prescription(prescription.id)

        with self.assertRaises(InvalidPrescriptionStateError):
            self.service.dispense_prescription(prescription.id)

        self.assertEqual(self.service.get_stock("MED1", "MAIN").quantity, 8)

    def test_controlled_medicine_requires_allow_list_authorisation(self):
        prescription = self.make_prescription([("CTRL", 1)], prescriber="DR-NOT-ALLOWED")

        with self.assertRaises(UnauthorisedPrescriberError):
            self.service.dispense_prescription(prescription.id)

        self.assertEqual(self.service.get_stock("CTRL", "MAIN").quantity, 4)
        self.assertEqual(
            self.service.get_prescription(prescription.id).status,
            PrescriptionStatus.PENDING,
        )


if __name__ == "__main__":
    unittest.main()
