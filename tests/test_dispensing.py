"""Dispensing contracts using fictional data and isolated SQLite files."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase, main
from unittest.mock import Mock, patch
import sqlite3

from database import connect
from dispensing import DispensingService
from init_db import initialize_database
from inventory import MAX_QUANTITY
from pharmacy import Pharmacy
from prescription import Prescription, PrescriptionLine
from repositories import BranchRepository, MedicineRepository, AuthorisedPrescriberRepository


class DispensingTests(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'demo.sqlite3'
        initialize_database(self.path)
        for branch in ('B1', 'B2'):
            BranchRepository(self.path).add_branch(branch, 'Fictional ' + branch)
        for code, kind in (('M1', 'ordinary'), ('M2', 'controlled')):
            MedicineRepository(self.path).add_medicine(code, 'Demo ' + code, 10, 2, kind)
        AuthorisedPrescriberRepository(self.path).add_prescriber('DEMO-DOC')
        self.service = DispensingService(self.path)
        for code in ('M1', 'M2'):
            self.service.inventory.receive_stock('B1', code, 10)

    def create(self, identifier='RX1', lines=None, branch='B1', prescriber=None):
        rx = Prescription(identifier, 'DEMO-PATIENT', branch,
                          lines=lines if lines is not None else [PrescriptionLine('M1', 3)],
                          prescriber_code=prescriber)
        return self.service.create_prescription(rx)

    def assert_state(self, identifier='RX1', status='pending', m1=10, m2=10):
        self.assertEqual(self.service.get_prescription(identifier).status.value, status)
        self.assertEqual(self.service.inventory.get_quantity('B1', 'M1'), m1)
        self.assertEqual(self.service.inventory.get_quantity('B1', 'M2'), m2)

    def test_ordinary(self):
        self.create()
        self.service.dispense_prescription('RX1')
        self.assert_state(status='dispensed', m1=7)

    def test_authorized_controlled(self):
        self.create(lines=[PrescriptionLine('M2', 2)], prescriber='DEMO-DOC')
        self.service.dispense_prescription('RX1')
        self.assert_state(status='dispensed', m2=8)

    def test_unauthorized_controlled(self):
        self.create(lines=[PrescriptionLine('M2', 2)], prescriber='UNKNOWN')
        with self.assertRaisesRegex(ValueError, 'authorised'):
            self.service.dispense_prescription('RX1')
        self.assert_state()

    def test_missing_authorization(self):
        self.create(lines=[PrescriptionLine('M2', 2)])
        with self.assertRaisesRegex(ValueError, 'authorised'):
            self.service.dispense_prescription('RX1')
        self.assert_state()

    def test_insufficient_stock(self):
        self.create(lines=[PrescriptionLine('M1', 11)])
        with self.assertRaisesRegex(ValueError, 'Insufficient'):
            self.service.dispense_prescription('RX1')
        self.assert_state()

    def test_multiline(self):
        self.create(lines=[PrescriptionLine('M1', 3), PrescriptionLine('M2', 4)], prescriber='DEMO-DOC')
        self.service.dispense_prescription('RX1')
        self.assert_state(status='dispensed', m1=7, m2=6)

    def test_rollback_after_first_deduction(self):
        self.create(lines=[PrescriptionLine('M1', 3), PrescriptionLine('M2', 11)], prescriber='DEMO-DOC')
        with patch.object(self.service.inventory, 'deduct_stock', wraps=self.service.inventory.deduct_stock) as deduct:
            with self.assertRaisesRegex(ValueError, 'Insufficient'):
                self.service.dispense_prescription('RX1')
            self.assertEqual(deduct.call_count, 1)
        self.assert_state()

    def test_rollback_on_status_write_failure(self):
        self.create()
        with closing(connect(self.path)) as conn:
            conn.execute("CREATE TRIGGER fail_status BEFORE UPDATE OF status ON Prescriptions BEGIN SELECT RAISE(ABORT, 'demo failure'); END")
            conn.commit()
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'demo failure'):
            self.service.dispense_prescription('RX1')
        self.assert_state()

    def test_branch_isolation(self):
        self.create(branch='B2')
        with self.assertRaisesRegex(ValueError, 'Insufficient'):
            self.service.dispense_prescription('RX1')
        self.service.inventory.receive_stock('B2', 'M1', 4)
        self.service.dispense_prescription('RX1')
        self.assert_state(status='dispensed')
        self.assertEqual(self.service.inventory.get_quantity('B2', 'M1'), 1)

    def test_duplicates(self):
        self.create(lines=[PrescriptionLine('M1', 2), PrescriptionLine('M1', 3)])
        self.assertEqual(self.service.get_prescription('RX1').lines, (PrescriptionLine('M1', 5),))
        self.service.dispense_prescription('RX1')
        self.assert_state(status='dispensed', m1=5)

    def test_repeated_dispensing(self):
        self.create()
        self.service.dispense_prescription('RX1')
        with self.assertRaisesRegex(ValueError, 'pending'):
            self.service.dispense_prescription('RX1')
        self.assert_state(status='dispensed', m1=7)

    def test_cancel_pending(self):
        self.create()
        self.service.cancel_prescription('RX1')
        self.assert_state(status='cancelled')
        with self.assertRaises(ValueError):
            self.service.cancel_prescription('RX1')

    def test_cancelled_dispensing(self):
        self.create()
        self.service.cancel_prescription('RX1')
        with self.assertRaises(ValueError):
            self.service.dispense_prescription('RX1')
        self.assert_state(status='cancelled')

    def test_cancel_after_dispensing(self):
        self.create()
        self.service.dispense_prescription('RX1')
        with self.assertRaises(ValueError):
            self.service.cancel_prescription('RX1')
        self.assert_state(status='dispensed', m1=7)

    def test_invalid_identifiers(self):
        for operation in (self.service.get_prescription, self.service.dispense_prescription, self.service.cancel_prescription):
            for identifier in (None, True, 42, '', '  ', 'MISSING'):
                with self.subTest(operation=operation.__name__, identifier=identifier):
                    with self.assertRaises((TypeError, ValueError)):
                        operation(identifier)
        for branch, code in (('MISSING', 'M1'), ('B1', 'MISSING')):
            with self.assertRaises(ValueError):
                self.create(branch=branch, lines=[PrescriptionLine(code, 1)])
        with self.assertRaises(ValueError):
            self.service.get_prescription('RX1')

    def test_quantity_limits(self):
        for lines in ([PrescriptionLine('M1', MAX_QUANTITY + 1)],
                      [PrescriptionLine('M1', MAX_QUANTITY), PrescriptionLine('M1', 1)]):
            with self.assertRaisesRegex(ValueError, 'SQLite'):
                self.create(lines=lines)
        self.create(lines=[PrescriptionLine('M1', MAX_QUANTITY)])
        self.assertEqual(self.service.get_prescription('RX1').lines[0].quantity, MAX_QUANTITY)

    def test_only_pending_creation_and_duplicate_id(self):
        rx = self.create()
        with self.assertRaises(sqlite3.IntegrityError):
            self.service.create_prescription(rx)
        rx.cancel()
        with self.assertRaisesRegex(ValueError, 'pending'):
            self.service.create_prescription(rx)
        self.assert_state()

    def test_persistence_and_facade(self):
        pharmacy = Pharmacy(self.path)
        pharmacy.create_prescription(Prescription('RX1', 'DEMO-PATIENT', 'B1', lines=[PrescriptionLine('M1', 3)]))
        pharmacy.dispense_prescription('RX1')
        reopened = Pharmacy(self.path)
        self.assertEqual(reopened.get_prescription('RX1').status.value, 'dispensed')
        self.assertEqual(reopened.get_quantity('B1', 'M1'), 7)
        self.create('RX2')
        reopened.cancel_prescription('RX2')
        self.assertEqual(DispensingService(self.path).get_prescription('RX2').status.value, 'cancelled')

    def test_competing_requests(self):
        for identifier in ('RX1', 'RX2'):
            self.create(identifier, lines=[PrescriptionLine('M1', 7)])
        barrier = Barrier(2)
        def dispense(identifier):
            service = DispensingService(self.path)
            barrier.wait(timeout=5)
            try:
                service.dispense_prescription(identifier)
                return 'dispensed'
            except ValueError as error:
                self.assertIn('Insufficient', str(error))
                return 'pending'
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(dispense, ('RX1', 'RX2')))
        self.assertCountEqual(results, ['dispensed', 'pending'])
        self.assertEqual(self.service.inventory.get_quantity('B1', 'M1'), 3)
        self.assertCountEqual([self.service.get_prescription(i).status.value for i in ('RX1', 'RX2')], results)

    def test_gui_refresh_on_success_and_failure(self):
        from gui.prescription_view import PrescriptionView
        view = Mock()
        view.selected_id.return_value = 'RX1'
        for success in (True, False):
            view.on_change.reset_mock()
            with patch('gui.prescription_view.run_action', return_value=success), patch('gui.prescription_view.messagebox.showinfo'):
                PrescriptionView._process_selected(view, Mock())
            view.on_change.assert_called_once_with()


if __name__ == '__main__':
    main()
