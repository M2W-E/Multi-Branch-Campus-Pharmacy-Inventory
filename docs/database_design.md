# Database design — Member 2

**Project:** CSC2105 Multi-Branch Campus Pharmacy Inventory, Dispensing and Reporting System.

## Purpose

SQLite provides persistent storage for dynamically registered medicines, branches, stock, prescriptions and the simulated prescriber allow-list. The database layer is separate from Tkinter and the domain models. All records used for testing and demonstration are fictional.

## Entity relationship diagram

```mermaid
erDiagram
    MEDICINES ||--o{ STOCK : stocked_as
    BRANCHES ||--o{ STOCK : holds
    BRANCHES ||--o{ PRESCRIPTIONS : receives
    PRESCRIPTIONS ||--o{ PRESCRIPTION_LINES : contains
    MEDICINES ||--o{ PRESCRIPTION_LINES : referenced_by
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

When a repository opens its own connection it commits on success, rolls back on error and closes it. When another member supplies `conn`, the repository does none of those three things. Member 4 owns the complete dispensing transaction and must check authorization, stock availability and current persisted status, deduct stock, then commit the status update atomically. Member 2's guarded status method returns True only when one pending record is changed to dispensed or cancelled. A terminal status cannot be changed by direct UPDATE under the installed trigger. The original save methods no longer upsert prescriptions: they insert new records and reject duplicate identifiers. The service must require pending for ordinary new prescriptions; the repository still permits trusted insertion of valid historical statuses. Adding individual lines via the repository requires a pending prescription. Direct raw SQL is not a substitute for the application service; the database is a local coursework system, not a complete access-control or audit system.

## Optional demonstration data

Run `python init_db.py` for ordinary initialization. Run `python init_db.py --database member2_demo.sqlite3 --seed` only for an optional disposable demonstration database. Seeding checks all six tables within a write transaction and skips any nonempty database. Re-running it will not reset stock or prescription status. No demo records are required for normal operation.

## Verification and remaining integration

The supplied correction package was independently run in a local Python environment: 19 regression test methods and 2 standalone price test methods passed (21 total). Covered: Decimal add/save/update, invalid prices, identifier constraints, terminal-state guards, duplicate prescription protection, rollback, safe seeding and non-destructive upgrade of an illustrative older table. The original 25 Member 2 persistence tests were retained in the repository, not included in the package, and must be run on the student's computer. The combined application and GUI have not been independently tested against the latest group branches. The team must still run current integration tests and review the monetary policy and insert-only prescription methods. Existing database backups and real migration validation remain the group's responsibility.

## AI assistance and student verification

This correction package and documentation were drafted with ChatGPT using the reviewed Member 2 branch as the basis. The student should review, understand and test each change, record the actual local results below and disclose AI assistance in the final examination report. No claim is made that the student independently authored all supplied changes.

- Local test command: `python -B -m unittest discover -s tests -v`
- Local results: **46 tests passed, 0 failures, 0 errors, 0 skipped.**
- Date and tester: **29 November 2026, nj3-art (Member 2).**
- Fix commit(s): **134be11, ce2dea6**
