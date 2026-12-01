import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pharmacy import Pharmacy
from medicine import OrdinaryMedicine
from prescription import Prescription, PrescriptionLine


class SystemIntegrationTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        database_path = Path(self.temp_dir.name) / "test.sqlite3"
        self.pharmacy = Pharmacy(database_path)

        self.pharmacy.add_branch("B1", "Main")

        self.pharmacy.add_medicine(
            OrdinaryMedicine("M1", "Demo Tablets", 500, 5)
        )

        self.pharmacy.receive_stock("B1", "M1", 8)

    def test_low_stock_updates_after_dispensing(self):
        # Arrange
        self.assertEqual(self.pharmacy.low_stock("B1"), [])

        # Act
        prescription = Prescription(
            prescription_id="RX1",
            patient_id="PAT1",
            branch_id="B1",
            lines=[
                PrescriptionLine("M1", 4)
            ]
        )

        self.pharmacy.create_prescription(prescription)
        self.pharmacy.dispense_prescription("RX1")

        # Assert
        self.assertEqual(
            self.pharmacy.get_quantity("B1", "M1"), 4
        )

        self.assertEqual(
            self.pharmacy.low_stock("B1"),
            [("B1", "M1", "Demo Tablets", 4, 5)]
        )


    def test_report_after_replenishment(self):
        # Arrange: dispense stock to reach the low-stock level
        prescription = Prescription(
            prescription_id="RX2",
            patient_id="PAT2",
            branch_id="B1",
            lines=[PrescriptionLine("M1", 4)]
        )

        self.pharmacy.create_prescription(prescription)
        self.pharmacy.dispense_prescription("RX2")

        self.assertEqual(
            self.pharmacy.low_stock("B1"),
            [("B1", "M1", "Demo Tablets", 4, 5)]
        )

        # Act: replenish stock
        self.pharmacy.receive_stock("B1", "M1", 10)

        # Assert: stock increases and leaves the low-stock report
        self.assertEqual(
            self.pharmacy.get_quantity("B1", "M1"), 14
        )

        self.assertEqual(self.pharmacy.low_stock("B1"), [])
    def test_failed_dispense_preserves_report(self):
        # Arrange
        original_report = self.pharmacy.low_stock("B1")

        prescription = Prescription(
            prescription_id="RX3",
            patient_id="PAT3",
            branch_id="B1",
            lines=[PrescriptionLine("M1", 100)]
        )

        self.pharmacy.create_prescription(prescription)

        # Act: attempt to dispense more stock than available
        with self.assertRaises(ValueError):
            self.pharmacy.dispense_prescription("RX3")

        # Assert: stock remains unchanged
        self.assertEqual(
            self.pharmacy.get_quantity("B1", "M1"), 8
        )

        # Report remains unchanged
        self.assertEqual(
            self.pharmacy.low_stock("B1"),
            original_report
        )

        # Prescription remains pending
        self.assertEqual(
            self.pharmacy.get_prescription("RX3").status.value,
            "pending"
        )
    def test_branch_reporting_isolation(self):
        # Arrange: create a second branch
        self.pharmacy.add_branch("B2", "Satellite")
        self.pharmacy.receive_stock("B2", "M1", 10)

        # Act: dispense four units from B1
        prescription = Prescription(
            prescription_id="RX4",
            patient_id="PAT4",
            branch_id="B1",
            lines=[PrescriptionLine("M1", 4)]
        )

        self.pharmacy.create_prescription(prescription)
        self.pharmacy.dispense_prescription("RX4")

        # Assert: verify independent stock balances
        self.assertEqual(
            self.pharmacy.get_quantity("B1", "M1"), 4
        )

        self.assertEqual(
            self.pharmacy.get_quantity("B2", "M1"), 10
        )

        # Verify branch-specific reports
        self.assertEqual(
            self.pharmacy.low_stock("B1"),
            [("B1", "M1", "Demo Tablets", 4, 5)]
        )

        self.assertEqual(
            self.pharmacy.low_stock("B2"), []
        )

        # Verify the combined report
        self.assertEqual(
            self.pharmacy.low_stock(),
            [("B1", "M1", "Demo Tablets", 4, 5)]
        )
    def test_restart_preserves_report(self):
        # Arrange: create and dispense a prescription
        prescription = Prescription(
            prescription_id="RX5",
            patient_id="PAT5",
            branch_id="B1",
            lines=[PrescriptionLine("M1", 4)]
        )

        self.pharmacy.create_prescription(prescription)
        self.pharmacy.dispense_prescription("RX5")

        original_report = self.pharmacy.low_stock("B1")

        # Act: reopen the same database
        database_path = Path(self.temp_dir.name) / "test.sqlite3"
        reopened_pharmacy = Pharmacy(database_path)

        # Assert: stock remains unchanged
        self.assertEqual(
            reopened_pharmacy.get_quantity("B1", "M1"), 4
        )

        # Report remains unchanged
        self.assertEqual(
            reopened_pharmacy.low_stock("B1"),
            original_report
        )

        # Prescription status is preserved
        self.assertEqual(
            reopened_pharmacy.get_prescription("RX5").status.value,
            "dispensed"
        )
    def test_exact_reorder_threshold(self):
        # Arrange
        self.assertEqual(self.pharmacy.low_stock("B1"), [])

        # Act: dispense three units to reach the reorder level
        prescription = Prescription(
            prescription_id="RX6",
            patient_id="PAT6",
            branch_id="B1",
            lines=[PrescriptionLine("M1", 3)]
        )

        self.pharmacy.create_prescription(prescription)
        self.pharmacy.dispense_prescription("RX6")

        # Assert: stock equals the reorder level
        self.assertEqual(
            self.pharmacy.get_quantity("B1", "M1"), 5
        )

        # Medicine must appear in the low-stock report
        self.assertEqual(
            self.pharmacy.low_stock("B1"),
            [("B1", "M1", "Demo Tablets", 5, 5)]
        )
    def test_zero_quantity_report(self):
        # Arrange
        self.assertEqual(
            self.pharmacy.get_quantity("B1", "M1"), 8
        )

        # Act: dispense all available stock
        prescription = Prescription(
            prescription_id="RX7",
            patient_id="PAT7",
            branch_id="B1",
            lines=[PrescriptionLine("M1", 8)]
        )

        self.pharmacy.create_prescription(prescription)
        self.pharmacy.dispense_prescription("RX7")

        # Assert: stock reaches zero
        self.assertEqual(
            self.pharmacy.get_quantity("B1", "M1"), 0
        )

        # Zero-stock medicine remains in the report
        self.assertEqual(
            self.pharmacy.low_stock("B1"),
            [("B1", "M1", "Demo Tablets", 0, 5)]
        )

        # Verify successful dispensing
        self.assertEqual(
            self.pharmacy.get_prescription("RX7").status.value,
            "dispensed"
        )
    def test_complete_pharmacy_workflow(self):
        # Arrange: register another medicine
        self.pharmacy.add_medicine(
            OrdinaryMedicine("M2", "Demo Vitamin C", 1000, 10)
        )

        self.pharmacy.receive_stock("B1", "M2", 15)

        # Create a multi-line prescription
        prescription = Prescription(
            prescription_id="RX8",
            patient_id="PAT8",
            branch_id="B1",
            lines=[
                PrescriptionLine("M1", 4),
                PrescriptionLine("M2", 6)
            ]
        )

        self.pharmacy.create_prescription(prescription)

        self.assertEqual(
            self.pharmacy.get_prescription("RX8").status.value,
            "pending"
        )

        # Act: dispense the prescription
        self.pharmacy.dispense_prescription("RX8")

        # Assert: verify both stock balances
        self.assertEqual(
            self.pharmacy.get_quantity("B1", "M1"), 4
        )

        self.assertEqual(
            self.pharmacy.get_quantity("B1", "M2"), 9
        )

        # Verify prescription status
        self.assertEqual(
            self.pharmacy.get_prescription("RX8").status.value,
            "dispensed"
        )

        # Verify the complete low-stock report
        self.assertEqual(
            self.pharmacy.low_stock("B1"),
            [
                ("B1", "M1", "Demo Tablets", 4, 5),
                ("B1", "M2", "Demo Vitamin C", 9, 10)
            ]
        )
if __name__ == "__main__":
    unittest.main()