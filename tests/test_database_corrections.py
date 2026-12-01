"""Regression tests for the corrections; all records are fictional."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from database import connect
from init_db import initialize_database, seed_database
from medicine import OrdinaryMedicine
from pharmacy import Pharmacy
from repositories import (MedicineRepository, BranchRepository, StockRepository,
                          PrescriptionRepository, AuthorisedPrescriberRepository)


class DatabaseCorrections(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'test.sqlite3'
        initialize_database(self.path)
        self.med = MedicineRepository(self.path)
        self.branch = BranchRepository(self.path)
        self.stock = StockRepository(self.path)
        self.rx = PrescriptionRepository(self.path)
        self.auth = AuthorisedPrescriberRepository(self.path)

    def reference(self):
        self.med.add_medicine('M1', 'Demo', Decimal('12.50'), 5, 'ordinary')
        self.branch.add_branch('B1', 'Demo branch')

    def prescription(self):
        self.reference()
        self.rx.save_prescription('R1','PAT-DEMO','B1',None,'pending',[('M1',2)])

    def test_decimal_add(self):
        self.reference()
        self.assertEqual(Decimal(str(self.med.get_medicine_by_code('M1')['unit_price'])), Decimal('12.50'))

    def test_decimal_save(self):
        self.reference()
        self.med.save_medicine('M1','Demo changed',Decimal('0.01'),5,'ordinary')
        self.assertEqual(Decimal(str(self.med.get_medicine_by_code('M1')['unit_price'])),Decimal('0.01'))

    def test_decimal_update(self):
        self.reference()
        self.assertTrue(self.med.update_medicine('M1','Demo',Decimal('99.99'),5,'ordinary'))
        self.assertEqual(Decimal(str(self.med.get_medicine_by_code('M1')['unit_price'])),Decimal('99.99'))

    def test_bad_price_all_writes(self):
        self.reference()
        for method in (self.med.add_medicine,self.med.save_medicine,self.med.update_medicine):
            for price in ('0','-1','NaN','Infinity','1E-1000','1E+1000','1.1234567890123456789'):
                with self.subTest(method=method.__name__,price=price), self.assertRaises(sqlite3.IntegrityError):
                    method('M1','Demo',price,5,'ordinary')
            with self.assertRaises(TypeError):
                method('M1','Demo',True,5,'ordinary')
        self.assertEqual(self.med.get_medicine_by_code('M1')['unit_price'],12.5)

    def test_reorder_level_sqlite_integer_limit(self):
        maximum = 2**63 - 1
        pharmacy = Pharmacy(self.path)
        pharmacy.add_medicine(OrdinaryMedicine('M1', 'At limit', 1, maximum))
        original = self.med.get_all_medicines()
        self.assertEqual(original[0]['reorder_level'], maximum)

        oversized = OrdinaryMedicine('M2', 'Over limit', 1, maximum + 1)
        self.assertEqual(oversized.reorder_level, maximum + 1)
        message = 'Reorder level.*9223372036854775807'
        with self.assertRaisesRegex(ValueError, message):
            pharmacy.add_medicine(oversized)
        self.assertEqual(self.med.get_all_medicines(), original)

        for write in (self.med.save_medicine, self.med.update_medicine):
            with self.subTest(method=write.__name__):
                with self.assertRaisesRegex(ValueError, message):
                    write('M1', 'Changed', 2, maximum + 1, 'ordinary')
                self.assertEqual(self.med.get_all_medicines(), original)

    def test_blank_identifiers(self):
        for bad in (None,'','   ','\t\n'):
            with self.subTest(bad=bad):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.med.add_medicine(bad,'Demo',1,0,'ordinary')
                with self.assertRaises(sqlite3.IntegrityError):
                    self.branch.add_branch(bad,'Demo')
                with self.assertRaises(sqlite3.IntegrityError):
                    self.auth.add_prescriber(bad)
        self.branch.add_branch('B1','Demo')
        with self.assertRaises(sqlite3.IntegrityError):
            self.rx.save_prescription_header(None,'PAT-DEMO','B1',None,'pending')

    def test_direct_infinite_price(self):
        with closing(connect(self.path)) as c:
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("INSERT INTO Medicines VALUES ('M1','Demo',?,0,'ordinary')",(float('inf'),))

    def test_status_guard(self):
        self.prescription()
        self.assertTrue(self.rx.update_prescription_status('R1','dispensed'))
        self.assertFalse(self.rx.update_prescription_status('R1','dispensed'))
        self.assertFalse(self.rx.update_prescription_status('R1','cancelled'))
        with self.assertRaises(ValueError):
            self.rx.update_prescription_status('R1','pending')
        self.assertEqual(self.rx.get_prescription('R1')['status'],'dispensed')

    def test_cancel_guard(self):
        self.prescription()
        self.assertTrue(self.rx.update_prescription_status('R1','cancelled'))
        self.assertFalse(self.rx.update_prescription_status('R1','dispensed'))

    def test_direct_status_guard(self):
        self.prescription()
        self.rx.update_prescription_status('R1','dispensed')
        with closing(connect(self.path)) as c:
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("UPDATE Prescriptions SET status='pending' WHERE prescription_id='R1'")

    def test_duplicate_prescription_cannot_replace_lines(self):
        self.prescription()
        self.rx.update_prescription_status('R1','dispensed')
        with self.assertRaises(sqlite3.IntegrityError):
            self.rx.save_prescription('R1','PAT-OTHER','B1',None,'pending',[('M1',9)])
        self.assertEqual(self.rx.get_prescription('R1')['status'],'dispensed')
        self.assertEqual(self.rx.get_prescription_lines('R1')[0]['quantity'],2)

    def test_header_cannot_replace_existing(self):
        self.prescription()
        with self.assertRaises(sqlite3.IntegrityError):
            self.rx.save_prescription_header('R1','PAT-OTHER','B1',None,'pending')
        self.assertEqual(self.rx.get_prescription('R1')['patient_id'],'PAT-DEMO')

    def test_terminal_cannot_add_line(self):
        self.prescription()
        self.rx.update_prescription_status('R1','cancelled')
        with self.assertRaises(sqlite3.IntegrityError):
            self.rx.add_prescription_line('R1','M1',1)

    def test_caller_rollback(self):
        self.prescription()
        self.stock.set_stock_quantity('M1','B1',10)
        with closing(connect(self.path)) as c:
            c.execute('BEGIN IMMEDIATE')
            self.stock.update_stock_quantity('M1','B1',8,conn=c)
            self.rx.update_prescription_status('R1','dispensed',conn=c)
            c.rollback()
        self.assertEqual(self.stock.get_stock_record('M1','B1')['quantity'],10)
        self.assertEqual(self.rx.get_prescription('R1')['status'],'pending')

    def test_invalid_line_rolls_back_header(self):
        self.reference()
        with self.assertRaises(sqlite3.IntegrityError):
            self.rx.save_prescription('R1','PAT-DEMO','B1',None,'pending',[('M1',2),('MISSING',1)])
        self.assertIsNone(self.rx.get_prescription('R1'))

    def test_seed_does_not_reset_stock_or_status(self):
        self.assertTrue(seed_database(self.path))
        self.stock.update_stock_quantity('MED-DEMO-001','BR-MAIN',11)
        self.rx.update_prescription_status('RX-DEMO-001','dispensed')
        self.assertFalse(seed_database(self.path))
        self.assertEqual(self.stock.get_stock_record('MED-DEMO-001','BR-MAIN')['quantity'],11)
        self.assertEqual(self.rx.get_prescription('RX-DEMO-001')['status'],'dispensed')

    def test_seed_skips_nonempty_database(self):
        self.reference()
        self.assertFalse(seed_database(self.path))
        self.assertEqual(len(self.med.get_all_medicines()),1)

    def test_reinitialize_preserves_data(self):
        self.reference()
        initialize_database(self.path)
        self.assertIsNotNone(self.med.get_medicine_by_code('M1'))

    def test_upgrade_old_table_protects_existing_data(self):
        old = Path(self.tmp.name) / 'old.sqlite3'
        with closing(connect(old)) as c:
            c.execute('CREATE TABLE Medicines(medicine_code TEXT PRIMARY KEY,name TEXT NOT NULL,unit_price NUMERIC NOT NULL,reorder_level INTEGER NOT NULL,medicine_type TEXT NOT NULL)')
            c.execute("INSERT INTO Medicines VALUES ('M1','Demo',5,0,'ordinary')")
            c.commit()
        initialize_database(old)
        with closing(connect(old)) as c:
            self.assertEqual(c.execute('SELECT COUNT(*) FROM Medicines').fetchone()[0],1)
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("INSERT INTO Medicines VALUES (NULL,'Bad',5,0,'ordinary')")
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("UPDATE Medicines SET unit_price=? WHERE medicine_code='M1'",(float('inf'),))

    def test_upgrade_rejects_invalid_existing_data_without_deleting(self):
        old = Path(self.tmp.name) / 'invalid.sqlite3'
        with closing(connect(old)) as c:
            c.execute('CREATE TABLE Medicines(medicine_code TEXT PRIMARY KEY,name TEXT NOT NULL,unit_price NUMERIC NOT NULL,reorder_level INTEGER NOT NULL,medicine_type TEXT NOT NULL)')
            c.execute("INSERT INTO Medicines VALUES (NULL,'Bad',5,0,'ordinary')")
            c.commit()
        with self.assertRaises(sqlite3.IntegrityError):
            initialize_database(old)
        with closing(connect(old)) as c:
            self.assertEqual(c.execute('SELECT COUNT(*) FROM Medicines').fetchone()[0],1)


if __name__ == '__main__':
    unittest.main()
