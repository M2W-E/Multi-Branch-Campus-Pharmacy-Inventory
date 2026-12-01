"""SQL persistence. A supplied connection always belongs to the caller."""
from contextlib import contextmanager
from decimal import Decimal
import sqlite3

from database import DATABASE_PATH, connect
from price_storage import sqlite_price


_SQLITE_MAX_INTEGER = 2**63 - 1


@contextmanager
def _managed_connection(database_path=DATABASE_PATH, conn=None):
    owned = conn is None
    connection = connect(database_path) if owned else conn
    try:
        yield connection, owned
        if owned:
            connection.commit()
    except Exception:
        if owned:
            connection.rollback()
        raise
    finally:
        if owned:
            connection.close()


def _row_to_dict(row):
    return dict(row) if row is not None else None


def _price(value):
    """Keep the existing repository's IntegrityError contract for bad values."""
    try:
        return sqlite_price(value)
    except ValueError as error:
        raise sqlite3.IntegrityError(str(error)) from error


def _sqlite_reorder_level(value):
    if isinstance(value, int) and value > _SQLITE_MAX_INTEGER:
        raise ValueError(f"Reorder level cannot exceed {_SQLITE_MAX_INTEGER} for SQLite storage.")
    return value


class _Repository:
    def __init__(self, database_path=DATABASE_PATH):
        self.database_path = database_path

    def _execute(self, sql, args=(), conn=None):
        with _managed_connection(self.database_path, conn) as (c, _):
            cursor = c.execute(sql, args)
            return cursor.rowcount, cursor.lastrowid

    def _one(self, sql, args=(), conn=None):
        with _managed_connection(self.database_path, conn) as (c, _):
            return _row_to_dict(c.execute(sql, args).fetchone())

    def _all(self, sql, args=(), conn=None):
        with _managed_connection(self.database_path, conn) as (c, _):
            return [dict(row) for row in c.execute(sql, args).fetchall()]


class MedicineRepository(_Repository):
    def add_medicine(self, medicine_code, name, unit_price: Decimal | int | float | str,
                     reorder_level, medicine_type, conn=None):
        self._execute('''INSERT INTO Medicines
            (medicine_code,name,unit_price,reorder_level,medicine_type)
            VALUES (?,?,?,?,?)''',
            (medicine_code, name, _price(unit_price),
             _sqlite_reorder_level(reorder_level), medicine_type), conn)

    def save_medicine(self, medicine_code, name, unit_price: Decimal | int | float | str,
                      reorder_level, medicine_type, conn=None):
        self._execute('''INSERT INTO Medicines
            (medicine_code,name,unit_price,reorder_level,medicine_type)
            VALUES (?,?,?,?,?) ON CONFLICT(medicine_code) DO UPDATE SET
            name=excluded.name, unit_price=excluded.unit_price,
            reorder_level=excluded.reorder_level, medicine_type=excluded.medicine_type''',
            (medicine_code, name, _price(unit_price),
             _sqlite_reorder_level(reorder_level), medicine_type), conn)

    def get_medicine_by_code(self, medicine_code, conn=None):
        return self._one('SELECT * FROM Medicines WHERE medicine_code=?', (medicine_code,), conn)

    def get_all_medicines(self, conn=None):
        return self._all('SELECT * FROM Medicines ORDER BY medicine_code', conn=conn)

    def update_medicine(self, medicine_code, name, unit_price: Decimal | int | float | str,
                        reorder_level, medicine_type, conn=None):
        count, _ = self._execute('''UPDATE Medicines SET name=?,unit_price=?,reorder_level=?,medicine_type=?
            WHERE medicine_code=?''',
            (name, _price(unit_price), _sqlite_reorder_level(reorder_level),
             medicine_type, medicine_code), conn)
        return count > 0

    def delete_medicine(self, medicine_code, conn=None):
        count, _ = self._execute('DELETE FROM Medicines WHERE medicine_code=?', (medicine_code,), conn)
        return count > 0


class BranchRepository(_Repository):
    def add_branch(self, branch_id, branch_name, conn=None):
        self._execute('INSERT INTO Branches(branch_id,branch_name) VALUES (?,?)', (branch_id,branch_name), conn)

    def save_branch(self, branch_id, branch_name, conn=None):
        self._execute('''INSERT INTO Branches(branch_id,branch_name) VALUES (?,?)
            ON CONFLICT(branch_id) DO UPDATE SET branch_name=excluded.branch_name''', (branch_id,branch_name), conn)

    def get_branch_by_id(self, branch_id, conn=None):
        return self._one('SELECT * FROM Branches WHERE branch_id=?', (branch_id,), conn)

    def get_all_branches(self, conn=None):
        return self._all('SELECT * FROM Branches ORDER BY branch_id', conn=conn)


class StockRepository(_Repository):
    def create_stock_record(self, medicine_code, branch_id, quantity, conn=None):
        _, rowid = self._execute('INSERT INTO Stock(medicine_code,branch_id,quantity) VALUES (?,?,?)',
                                 (medicine_code,branch_id,quantity), conn)
        return int(rowid)

    def set_stock_quantity(self, medicine_code, branch_id, quantity, conn=None):
        self._execute('''INSERT INTO Stock(medicine_code,branch_id,quantity) VALUES (?,?,?)
            ON CONFLICT(medicine_code,branch_id) DO UPDATE SET quantity=excluded.quantity''',
            (medicine_code,branch_id,quantity), conn)

    def get_stock_record(self, medicine_code, branch_id, conn=None):
        return self._one('SELECT * FROM Stock WHERE medicine_code=? AND branch_id=?', (medicine_code,branch_id), conn)

    def get_stock_for_branch(self, branch_id, conn=None):
        return self._all('SELECT * FROM Stock WHERE branch_id=? ORDER BY medicine_code', (branch_id,), conn)

    def get_all_stock_records(self, conn=None):
        return self._all('SELECT * FROM Stock ORDER BY branch_id,medicine_code', conn=conn)

    def update_stock_quantity(self, medicine_code, branch_id, quantity, conn=None):
        count, _ = self._execute('UPDATE Stock SET quantity=? WHERE medicine_code=? AND branch_id=?',
                                 (quantity,medicine_code,branch_id), conn)
        return count > 0


class PrescriptionRepository(_Repository):
    def save_prescription_header(self, prescription_id, patient_id, branch_id, prescriber_code, status, conn=None):
        """Insert only: an existing prescription must never be silently replaced."""
        self._execute('''INSERT INTO Prescriptions
            (prescription_id,patient_id,branch_id,prescriber_code,status) VALUES (?,?,?,?,?)''',
            (prescription_id,patient_id,branch_id,prescriber_code,status), conn)

    def add_prescription_line(self, prescription_id, medicine_code, quantity, conn=None):
        with _managed_connection(self.database_path, conn) as (c, _):
            cursor = c.execute('''INSERT INTO Prescription_Lines(prescription_id,medicine_code,quantity)
                SELECT ?,?,? FROM Prescriptions WHERE prescription_id=? AND status='pending' ''',
                (prescription_id,medicine_code,quantity,prescription_id))
            if cursor.rowcount != 1:
                raise sqlite3.IntegrityError('Prescription must exist and be pending')
            return int(cursor.lastrowid)

    def save_prescription(self, prescription_id, patient_id, branch_id, prescriber_code, status, lines, conn=None):
        """Insert header and lines atomically; never replace an existing record.

        A supplied connection is not committed or rolled back by this method.
        Historical statuses are accepted for trusted record import; normal
        creation must require pending in the dispensing service.
        """
        normalized = [(line['medicine_code'],line['quantity']) if isinstance(line,dict)
                      else (line[0],line[1]) for line in lines]
        if not normalized:
            raise ValueError('A prescription must contain at least one line.')
        with _managed_connection(self.database_path, conn) as (c, _):
            self.save_prescription_header(prescription_id,patient_id,branch_id,prescriber_code,status,conn=c)
            c.executemany('INSERT INTO Prescription_Lines(prescription_id,medicine_code,quantity) VALUES (?,?,?)',
                          [(prescription_id,code,qty) for code,qty in normalized])

    def get_prescription(self, prescription_id, conn=None):
        return self._one('SELECT * FROM Prescriptions WHERE prescription_id=?', (prescription_id,), conn)

    def get_prescription_lines(self, prescription_id, conn=None):
        return self._all('SELECT * FROM Prescription_Lines WHERE prescription_id=? ORDER BY line_id', (prescription_id,), conn)

    def get_prescription_with_lines(self, prescription_id, conn=None):
        with _managed_connection(self.database_path, conn) as (c, owned):
            if owned:
                c.execute('BEGIN')
            header = self.get_prescription(prescription_id, conn=c)
            if header is not None:
                header['lines'] = self.get_prescription_lines(prescription_id, conn=c)
            return header

    def update_prescription_status(self, prescription_id, status, conn=None):
        """Return True only for a pending-to-terminal transition."""
        if status not in ('dispensed','cancelled'):
            raise ValueError('New status must be dispensed or cancelled.')
        count, _ = self._execute("UPDATE Prescriptions SET status=? WHERE prescription_id=? AND status='pending'",
                                 (status,prescription_id), conn)
        return count == 1


class AuthorisedPrescriberRepository(_Repository):
    def add_prescriber(self, prescriber_code, conn=None):
        self._execute('INSERT INTO Authorised_Prescribers(prescriber_code) VALUES (?)', (prescriber_code,), conn)

    def save_prescriber(self, prescriber_code, conn=None):
        self._execute('''INSERT INTO Authorised_Prescribers(prescriber_code) VALUES (?)
            ON CONFLICT(prescriber_code) DO NOTHING''', (prescriber_code,), conn)

    def is_authorised(self, prescriber_code, conn=None):
        if prescriber_code is None:
            return False
        return self._one('SELECT prescriber_code FROM Authorised_Prescribers WHERE prescriber_code=?', (prescriber_code,), conn) is not None

    def get_all_prescribers(self, conn=None):
        return self._all('SELECT * FROM Authorised_Prescribers ORDER BY prescriber_code', conn=conn)
