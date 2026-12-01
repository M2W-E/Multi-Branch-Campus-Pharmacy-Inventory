# Database design — Member 2

**Project:** CSC2105 Multi-Branch Campus Pharmacy Inventory, Dispensing and Reporting System.

## Purpose

SQLite provides persistent storage for dynamically registered medicines, branches, stock, prescriptions and the simulated prescriber allow-list. The database layer is separate from Tkinter and the domain models. All records used for testing and demonstration are fictional.

## Entity relationship diagram

```mermaid
erDiagram
    MEDICINES ||..o{ STOCK : stocked_as
    BRANCHES ||..o{ STOCK : holds
    BRANCHES ||..o{ PRESCRIPTIONS : receives
    PRESCRIPTIONS ||..o{ PRESCRIPTION_LINES : contains
    MEDICINES ||..o{ PRESCRIPTION_LINES : referenced_by
    MEDICINES {
        string medicine_code PK
        string name
        numeric unit_price
        int reorder_level
        string medicine_type
    }
    BRANCHES {
        string branch_id PK
        string branch_name
    }
    STOCK {
        int stock_id PK
        string medicine_code FK
        string branch_id FK
        int quantity
    }
    PRESCRIPTIONS {
        string prescription_id PK
        string patient_id
        string branch_id FK
        string prescriber_code
        string status
    }
    PRESCRIPTION_LINES {
        int line_id PK
        string prescription_id FK
        string medicine_code FK
        int quantity
    }
    AUTHORISED_PRESCRIBERS {
        string prescriber_code PK
    }
```

A complete application prescription requires at least one line; the SQL schema alone does not impose that minimum. `prescriber_code` in Prescriptions is deliberately not a foreign key to the allow-list: unauthorized or absent codes can be recorded, and the dispensing service applies the controlled-medicine rule. The diagram therefore shows no foreign key for that lookup.

The dotted relationships are non-identifying because the child rows have
their own primary keys. `Stock` additionally has a unique constraint on
`(medicine_code, branch_id)`.

## Schema and constraints

| Table | Purpose | Key constraints |
|---|---|---|
| Medicines | Medicine catalogue | Unique, nonblank code; positive finite numeric price; nonnegative integer reorder level; ordinary/controlled type |
| Branches | Pharmacy locations | Unique, nonblank branch ID; nonblank name |
| Stock | Quantity at a particular branch | Unique medicine/branch pair; valid foreign keys; nonnegative integer quantity |
| Prescriptions | Prescription header | Unique, nonblank text ID; valid branch; pending/dispensed/cancelled status |
| Prescription_Lines | Medicine requests | Valid medicine/prescription foreign keys; positive integer quantity |
| Authorised_Prescribers | Simulated allow-list | Unique, nonblank code |

SQLite foreign keys are enabled for each connection. Existing tables are not dropped or rebuilt. New constraints are declared on fresh tables and equivalent identifier/finite-price triggers cover the original tables. Initialization checks existing records for invalid primary identifiers, invalid prices and foreign-key violations; if detected it rolls back the schema upgrade and reports the problem. It does not silently repair or delete records. Back up an existing database before initializing it with the updated schema.

## Repository layer

`database.connect()` opens a configured SQLite connection; the caller is responsible for closing it. `repositories.py` uses parameterized SQL, shares connection-management helpers and preserves the original public method names and arguments.

| Repository | Main operations |
|---|---|
| MedicineRepository | add_medicine, save_medicine, update_medicine, get_medicine_by_code, get_all_medicines, delete_medicine |
| BranchRepository | add_branch, save_branch, get_branch_by_id, get_all_branches |
| StockRepository | create_stock_record, set_stock_quantity, update_stock_quantity, get_stock_record, get_stock_for_branch, get_all_stock_records |
| PrescriptionRepository | save_prescription_header, save_prescription, add_prescription_line, get_prescription, get_prescription_lines, get_prescription_with_lines, update_prescription_status |
| AuthorisedPrescriberRepository | add_prescriber, save_prescriber, is_authorised, get_all_prescribers |

Repositories return dictionaries for records and lists of dictionaries for collections. The price boundary accepts Decimal, int, float and numeric strings. Invalid numeric values raise sqlite3.IntegrityError from repository methods (preserving the existing invalid-price test contract); unsupported types such as bool raise TypeError. `price_storage.sqlite_price()` itself raises ValueError for invalid numeric values.

### Monetary policy

The project retains its SQLite NUMERIC column and uses the group's existing `sqlite_price()` helper in all three medicine write operations. The helper checks whether the original Decimal value can be recovered by converting the SQLite numeric representation through `Decimal(str(value))`. Non-finite, nonpositive, underflowing, overflowing or precision-losing values are rejected. This is a bounded round-trip policy, not arbitrary-precision decimal storage: SQLite may store REAL using binary floating point. A future exact accounting system would use a separately agreed minor-unit representation. The application and reports should not assume arbitrary-precision SQL arithmetic. Domain code reconstructs Decimal from the returned numeric value via `Decimal(str(value))`.

## Transactions and lifecycle

`repositories._managed_connection()` commits or rolls back and closes a
connection it opened. With a supplied `conn`, responsibility stays with the
caller. `DispensingService._transaction()` opens one connection and starts
`BEGIN IMMEDIATE`. The service reloads the persisted prescription, checks
pending status, authorization and branch stock, and deducts each line on that
connection. It updates the status and commits only after all writes succeed.
Any exception rolls back all changes in the transaction. The repository's
pending-only update returns `True` if it updates one row. A database trigger
guards terminal status against direct updates. Prescription saves insert new
records and reject duplicate IDs. The service requires pending status for
creation. The repository supports trusted insertion of historical statuses
and permits adding an individual line only to a pending prescription.

## Optional demonstration data

Run `python init_db.py` for ordinary initialization. Run `python init_db.py --database member2_demo.sqlite3 --seed` only for an optional disposable demonstration database. Seeding checks all six tables within a write transaction and skips any nonempty database. Re-running it will not reset stock or prescription status. No demo records are required for normal operation.

## Current implementation evidence

Reviewed on 1 December 2026 on `milestones-1-2-completion`. At baseline
`b38acd8`, `python -B -m unittest discover -s tests -v` passed **201 tests in
7.076 s**. With the reorder-level correction and its regression, the same
command passed **202 tests in 6.546 s**, with zero failures, errors or skips
and exit `0`. Interactive checks are pending.

| Criterion | Current source and method or constraint | Representative test |
|---|---|---|
| Domain classes | `medicine.py` `Medicine`, `OrdinaryMedicine`, `ControlledMedicine`; `prescription.py` `Prescription`, `PrescriptionLine`, `PrescriptionStatus`. Constructors validate input and the line dataclass is frozen. | `test_medicine.py::test_supported_price_inputs_become_decimal`, `test_prescription.py::test_valid_default_prescription`, `test_prescription.py::test_quantity_is_immutable`. |
| Inheritance and overriding | `medicine.py` `Medicine.can_dispense()` is abstract; both concrete subclasses override it. `DispensingService.dispense_prescription()` calls it through the resolved medicine object. | `test_medicine.py::test_both_concrete_classes_inherit_from_medicine`, `test_medicine.py::test_parent_is_abstract`, `test_medicine.py::test_polymorphic_calls_use_each_medicine_policy`. |
| Unique medicine codes | `pharmacy.py` `Pharmacy.add_medicine()`, `repositories.py` `MedicineRepository.add_medicine()`, `schema.sql` `Medicines.medicine_code` primary key. `save_medicine()` is an explicit upsert. | `test_member2_persistence.py::test_duplicate_medicine_code_rejected`. |
| Positive price | `medicine.py` `Medicine.unit_price`; `price_storage.py` `sqlite_price()` via `MedicineRepository.add_medicine()`, `save_medicine()`, `update_medicine()`; `schema.sql` price check and triggers. | `test_medicine.py::test_zero_and_negative_prices_are_rejected`, `test_database_corrections.py::test_bad_price_all_writes`, `test_database_corrections.py::test_direct_infinite_price`. |
| Non-negative reorder level | `medicine.py` `Medicine.reorder_level` validates a non-negative integer and rejects Booleans. `repositories.py` `_sqlite_reorder_level()` checks the SQLite upper limit on medicine writes, and `schema.sql` checks that stored values are non-negative integers. | `test_medicine.py::test_reorder_level_accepts_zero_and_positive_integers`, `test_medicine.py::test_negative_reorder_level_is_rejected`, `test_member2_persistence.py::test_invalid_reorder_level_rejected`, `test_database_corrections.py::test_reorder_level_sqlite_integer_limit`. |
| Non-negative branch stock | `inventory.py` `InventoryService.receive_stock()` and `deduct_stock()`; guarded deduction and `schema.sql` `Stock.quantity` check. | `test_member2_persistence.py::test_negative_stock_rejected`, `test_inventory.py::test_invalid_receipts`, `test_dispensing.py::test_insufficient_stock`. |
| SQLite persistence | `database.py` `connect()` enables foreign keys; `repositories.py` `MedicineRepository.add_medicine()` and `PrescriptionRepository.save_prescription()` write persistent records. | `test_member2_persistence.py::test_save_and_retrieve_medicine`, `test_member2_persistence.py::test_prescription_header_and_lines_persistence`. |
| Atomic dispensing | `dispensing.py` `DispensingService.dispense_prescription()` uses `InventoryService.deduct_stock()` and `PrescriptionRepository.update_prescription_status()` on one connection. | `test_dispensing.py::test_multiline`, `test_dispensing.py::test_rollback_after_first_deduction`, `test_dispensing.py::test_rollback_on_status_write_failure`. |
| Commit and rollback | `DispensingService._transaction()` commits or rolls back; `repositories.py` `_managed_connection()` distinguishes owned and caller-supplied connections. | `test_inventory.py::test_deduction_commit_and_persistence`, `test_database_corrections.py::test_caller_rollback`, `test_database_corrections.py::test_invalid_line_rolls_back_header`. |
| Controlled authorization | `ControlledMedicine.can_dispense()` checks an exact code; `AuthorisedPrescriberRepository.get_all_prescribers()` supplies the SQLite allow-list to `DispensingService.dispense_prescription()`. | `test_dispensing.py::test_authorized_controlled`, `test_dispensing.py::test_unauthorized_controlled`, `test_dispensing.py::test_missing_authorization`. |
| Prescription transitions | `Prescription.mark_dispensed()` and `cancel()` use `_require_pending()`. `PrescriptionRepository.update_prescription_status()` and `schema.sql` enforce durable transition guards. | `test_dispensing.py::test_repeated_dispensing`, `test_dispensing.py::test_cancel_pending`, `test_database_corrections.py::test_direct_status_guard`. |
| Database schema | `schema.sql` declares six tables and key constraints. `init_db.py` `initialize_database()` applies the schema and checks existing primary identifiers, prices and foreign keys. | `test_member2_persistence.py::test_initialize_database_creates_required_tables`, `test_member2_persistence.py::test_foreign_keys_enabled_for_each_connection`, `test_database_corrections.py::test_reinitialize_preserves_data`. |
| Fictional seed data | `init_db.py` `seed_database()` inserts fictional sample records into an empty database in one transaction. | `test_member2_persistence.py::test_seed_includes_required_demo_codes`, `test_database_corrections.py::test_seed_skips_nonempty_database`, `test_database_corrections.py::test_seed_does_not_reset_stock_or_status`. |
| Persistence after reopening | `database.connect()`, repository read methods, and `DispensingService.get_prescription()` reconstruct stored data using the same file. The facade also queries fresh stock and status. | `test_member2_persistence.py::test_persistence_after_close_and_reopen`, `test_member2_persistence.py::test_branch_isolation_after_reopen`, `test_dispensing.py::test_persistence_and_facade`. |

**Reorder-level boundary correction.** Before the fix, registering an
`OrdinaryMedicine` with `reorder_level=2**63` raised `OverflowError` while
binding the SQL parameters. `MedicineRepository.add_medicine()`,
`save_medicine()` and `update_medicine()` now reject Python integers above
`9223372036854775807` with a `ValueError` that states the SQLite limit.
`Medicine.reorder_level` still accepts any non-negative Python integer.

The focused regression reproduced `OverflowError` before the change. After
the change it passed in **0.059 s**. It verifies that the SQLite maximum
round-trips, that registration at `2**63` raises the validation error and
that the rejected registration, upsert and update leave the catalogue intact.
The Tkinter error popup still awaits manual verification.

**Student verification.** Explain the schema keys and transaction ownership,
then personally verify the GUI cases and capture evidence using fictional data.
Retain Member 2's historical results. Codex assisted with the source review,
boundary correction, regression test, test runs and documentation updates.

## Historical verification of Member 2's correction package

The supplied correction package was independently run in a local Python environment: 19 regression test methods and 2 standalone price test methods passed (21 total). Covered: Decimal add/save/update, invalid prices, identifier constraints, terminal-state guards, duplicate prescription protection, rollback, safe seeding and non-destructive upgrade of an illustrative older table. The original 25 Member 2 persistence tests were retained in the repository, not included in the package, and must be run on the student's computer. The combined application and GUI have not been independently tested against the latest group branches. The team must still run current integration tests and review the monetary policy and insert-only prescription methods. Existing database backups and real migration validation remain the group's responsibility.

## AI assistance and student verification

This correction package and documentation were drafted with ChatGPT using the reviewed Member 2 branch as the basis. The student should review, understand and test each change, record the actual local results below and disclose AI assistance in the final examination report. No claim is made that the student independently authored all supplied changes.

- Local test command: `python -B -m unittest discover -s tests -v`
- Local results: **46 tests passed, 0 failures, 0 errors, 0 skipped.**
- Date and tester: **29 November 2026, nj3-art (Member 2).**
- Fix commit(s): **134be11, ce2dea6**
