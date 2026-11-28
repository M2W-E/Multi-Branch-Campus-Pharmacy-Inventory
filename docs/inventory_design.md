# Member 3 — Branch Inventory & Stock Management Design

**Author:** Lwanga Darren Jordan  
**Branch:** `member3-inventory`  
**Module:** `inventory.py`  
**Unit Tests:** `tests/test_inventory.py`

---

## 1. Stock Receipt & Validation
The `InventoryService.receive_stock(branch_id, medicine_code, quantity, *, conn=None)` method manages adding newly received stock to a specific branch:
* **Positive Integer Enforcement:** Before opening a write transaction, `positive_quantity(quantity)` verifies that `type(quantity) is int` and `0 < quantity <= MAX_QUANTITY` (`2**63 - 1`). This explicitly rejects zero (`0`), negative numbers (`-1`), floats (`1.5`), booleans (`True` / `False`), and integers exceeding SQLite's 64-bit signed integer limit.
* **Referential Verification:** `_validate_pair()` checks via `BranchRepository` and `MedicineRepository` that both `branch_id` and `medicine_code` exist before writing, raising a `ValueError` if either is missing.
* **Atomic Upsert:** Stock updates execute inside a `BEGIN IMMEDIATE` transaction using SQLite's `INSERT INTO Stock ... ON CONFLICT(medicine_code, branch_id) DO UPDATE SET quantity = Stock.quantity + excluded.quantity`, guarded against integer overflow.

## 2. Independent Branch Balances & Queries
Stock is keyed on the composite pair `(medicine_code, branch_id)` in the `Stock` table:
* Receiving stock at Branch `B1` (`Main`) updates only `(medicine_code, "B1")` and leaves Branch `B2` (`Satellite`) completely untouched.
* Querying `get_quantity(branch_id, medicine_code)` validates both entities and returns `0` when no stock record exists yet for that branch, without creating phantom rows or affecting other branches.
* `list_stock(branch_id=None)` retrieves branch-isolated balances via `StockRepository.get_stock_for_branch(branch_id)` or all stock records across branches when `branch_id` is omitted, raising a `ValueError` for nonexistent branches.

## 3. Guarded Stock Deduction & Transaction Integration
The `InventoryService.deduct_stock(branch_id, medicine_code, quantity, *, conn)` method enforces strict concurrency and atomicity rules for Member 4's dispensing workflow:
* **Active Transaction Requirement:** `deduct_stock` refuses to run unless the caller passes an active SQLite connection already inside a transaction (`conn is not None and conn.in_transaction`). It intentionally does **not** call `commit()`, allowing multi-line prescriptions to commit or roll back as a single atomic unit.
* **Non-Negative Guard:** The SQL statement `UPDATE Stock SET quantity = quantity - ? WHERE branch_id = ? AND medicine_code = ? AND quantity >= ?` checks stock sufficiency atomically at the database row level. If `cursor.rowcount != 1`, it raises `ValueError("Insufficient stock...")` so the dispensing service can roll back the entire prescription without leaving negative stock.

## 4. Integration & Defect Log
* **Database Layer Alignment:** Merged upstream updates from `origin/member2-database-persistence` (`database.py`, `repositories.py`, `schema.sql`, `init_db.py`) and verified full compatibility across all repository and inventory operations.
* **Windows SQLite File-Lock Resolution:** During unit test teardown on Windows (Python 3.14), `tempfile.TemporaryDirectory()` raised `PermissionError: [WinError 32]` when unlinking `test.sqlite3` because SQLite connection handles opened by test setup repositories remained uncollected until garbage collection. Added explicit garbage collection (`gc.collect()`) inside `DatabaseCase._cleanup_tempdir` in `tests/test_inventory.py` and verified that `InventoryService._connection()` closes all connections cleanly in a `finally` block.
* **Expanded Coverage:** Added test coverage for committed deduction persistence across service re-instantiation, active transaction enforcement (`conn=None` and non-transactional connections), invalid deduction quantities, branch-specific and global `list_stock()` queries, and invalid branch/medicine lookups.

## 5. Actual Unit Test Output

### Targeted Inventory Suite (6 tests)
Command executed:
```bash
python -B -m unittest discover -s tests -p "test_inventory.py" -v