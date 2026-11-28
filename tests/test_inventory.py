import gc
import tempfile
import unittest
from pathlib import Path
from init_db import initialize_database
from repositories import MedicineRepository, BranchRepository, AuthorisedPrescriberRepository
from inventory import InventoryService
from database import connect


class DatabaseCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._cleanup_tempdir)
        self.path = Path(self.tmp.name) / "test.sqlite3"
        initialize_database(self.path)
        self.medicines = MedicineRepository(self.path)
        self.branches = BranchRepository(self.path)
        self.branches.add_branch("B1", "Main")
        self.branches.add_branch("B2", "Satellite")
        self.medicines.add_medicine("M1", "Ordinary demo", 500, 5, "ordinary")
        self.medicines.add_medicine("M2", "Controlled demo", 1000, 2, "controlled")
        AuthorisedPrescriberRepository(self.path).add_prescriber("DOC-TEST")

    def _cleanup_tempdir(self):
        gc.collect()
        self.tmp.cleanup()


class InventoryTests(DatabaseCase):
    def test_receipt_and_branch_isolation(self):
        stock = InventoryService(self.path)
        self.assertEqual(stock.receive_stock("B1", "M1", 4), 4)
        self.assertEqual(stock.receive_stock("B1", "M1", 3), 7)
        self.assertEqual(stock.get_quantity("B2", "M1"), 0)
        self.assertEqual(stock.receive_stock("B2", "M1", 2), 2)
        self.assertEqual(stock.get_quantity("B1", "M1"), 7)

    def test_invalid_receipts(self):
        stock = InventoryService(self.path)
        for amount in (0, -1, True, 1.5, 2**63):
            with self.assertRaises(ValueError):
                stock.receive_stock("B1", "M1", amount)
        with self.assertRaises(ValueError):
            stock.receive_stock("MISSING", "M1", 2)
        with self.assertRaises(ValueError):
            stock.receive_stock("B1", "MISSING_MED", 2)

    def test_deduction_and_rollback(self):
        stock = InventoryService(self.path)
        stock.receive_stock("B1", "M1", 5)
        conn = connect(self.path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            stock.deduct_stock("B1", "M1", 3, conn=conn)
            with self.assertRaises(ValueError):
                stock.deduct_stock("B1", "M1", 3, conn=conn)
            conn.rollback()
        finally:
            conn.close()
        self.assertEqual(stock.get_quantity("B1", "M1"), 5)

    def test_deduction_commit_and_persistence(self):
        stock = InventoryService(self.path)
        stock.receive_stock("B1", "M1", 10)
        conn = connect(self.path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            stock.deduct_stock("B1", "M1", 4, conn=conn)
            conn.commit()
        finally:
            conn.close()

        # Re-instantiate service to verify SQLite persistence across restarts
        reloaded_stock = InventoryService(self.path)
        self.assertEqual(reloaded_stock.get_quantity("B1", "M1"), 6)

    def test_deduction_requires_active_transaction_and_valid_quantity(self):
        stock = InventoryService(self.path)
        stock.receive_stock("B1", "M1", 10)

        # Must fail when conn is None
        with self.assertRaises(ValueError):
            stock.deduct_stock("B1", "M1", 2, conn=None)

        # Must fail when conn is open but not inside a transaction
        conn = connect(self.path)
        try:
            with self.assertRaises(ValueError):
                stock.deduct_stock("B1", "M1", 2, conn=conn)

            conn.execute("BEGIN IMMEDIATE")
            for bad_amount in (0, -2, True, 1.5):
                with self.assertRaises(ValueError):
                    stock.deduct_stock("B1", "M1", bad_amount, conn=conn)
            conn.rollback()
        finally:
            conn.close()

        self.assertEqual(stock.get_quantity("B1", "M1"), 10)

    def test_list_stock_and_invalid_queries(self):
        stock = InventoryService(self.path)
        stock.receive_stock("B1", "M1", 8)
        stock.receive_stock("B2", "M2", 3)

        b1_records = stock.list_stock("B1")
        self.assertEqual(len(b1_records), 1)
        self.assertEqual(b1_records[0]["quantity"], 8)

        all_records = stock.list_stock()
        self.assertEqual(len(all_records), 2)

        with self.assertRaises(ValueError):
            stock.list_stock("MISSING")
        with self.assertRaises(ValueError):
            stock.get_quantity("MISSING", "M1")
        with self.assertRaises(ValueError):
            stock.get_quantity("B1", "MISSING_MED")