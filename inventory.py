"""Branch-specific inventory operations."""
from contextlib import contextmanager
from database import connect, DATABASE_PATH
from repositories import BranchRepository, MedicineRepository, StockRepository

MAX_QUANTITY = 2**63 - 1


def positive_quantity(quantity):
    if type(quantity) is not int or not 0 < quantity <= MAX_QUANTITY:
        raise ValueError("Quantity must be a positive integer within SQLite range.")
    return quantity


class InventoryService:
    def __init__(self, database_path=DATABASE_PATH):
        self.database_path = database_path
        self.branches = BranchRepository(database_path)
        self.medicines = MedicineRepository(database_path)
        self.stock = StockRepository(database_path)

    @contextmanager
    def _connection(self, conn=None, write=False):
        if conn is not None:
            yield conn
            return
        connection = connect(self.database_path)
        try:
            if write:
                connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _validate_pair(self, branch_id, medicine_code, conn):
        if not self.branches.get_branch_by_id(branch_id, conn=conn):
            raise ValueError("Branch does not exist.")
        if not self.medicines.get_medicine_by_code(medicine_code, conn=conn):
            raise ValueError("Medicine does not exist.")

    def receive_stock(self, branch_id, medicine_code, quantity, *, conn=None):
        positive_quantity(quantity)
        with self._connection(conn, write=True) as connection:
            self._validate_pair(branch_id, medicine_code, connection)
            cursor = connection.execute("""
                INSERT INTO Stock (medicine_code, branch_id, quantity)
                VALUES (?, ?, ?)
                ON CONFLICT(medicine_code, branch_id) DO UPDATE
                SET quantity = Stock.quantity + excluded.quantity
                WHERE Stock.quantity <= ? - excluded.quantity
            """, (medicine_code, branch_id, quantity, MAX_QUANTITY))
            if cursor.rowcount != 1:
                raise ValueError("Stock quantity exceeds SQLite range.")
            return self.get_quantity(branch_id, medicine_code, conn=connection)

    def get_quantity(self, branch_id, medicine_code, *, conn=None):
        with self._connection(conn) as connection:
            self._validate_pair(branch_id, medicine_code, connection)
            record = self.stock.get_stock_record(medicine_code, branch_id, conn=connection)
            return record["quantity"] if record else 0

    def list_stock(self, branch_id=None, *, conn=None):
        with self._connection(conn) as connection:
            if branch_id is None:
                return self.stock.get_all_stock_records(conn=connection)
            if not self.branches.get_branch_by_id(branch_id, conn=connection):
                raise ValueError("Branch does not exist.")
            return self.stock.get_stock_for_branch(branch_id, conn=connection)

    def deduct_stock(self, branch_id, medicine_code, quantity, *, conn):
        positive_quantity(quantity)
        if conn is None or not conn.in_transaction:
            raise ValueError("Stock deduction requires an active transaction.")
        cursor = conn.execute("""
            UPDATE Stock SET quantity = quantity - ?
            WHERE branch_id = ? AND medicine_code = ? AND quantity >= ?
        """, (quantity, branch_id, medicine_code, quantity))
        if cursor.rowcount != 1:
            raise ValueError(f"Insufficient stock for {medicine_code} at {branch_id}.")
