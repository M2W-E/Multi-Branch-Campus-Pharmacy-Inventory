# Member 4: Prescription Dispensing

This submission covers pending-prescription validation, controlled-medicine
prescriber authorisation, and atomic SQLite dispensing. A failed dispense
leaves every stock row and the prescription status unchanged.

## Member 4 files and shared infrastructure

- `dispensing.py`: dispensing service.
- `tests/test_dispensing.py`: validation, success, duplicate/cancelled, and
  transaction rollback tests.
- `repository.py`: shared persistence boundary and SQLite transaction logic.
- `domain.py`: shared medicine and prescription rules.
- `database.py`, `repositories.py`, and `schema.sql`: shared database
  interfaces and schema.

## Dependencies and setup

Python 3.10 or later; the project uses only the standard library, including
`sqlite3`. The repository initializes the tables from `schema.sql` when it
opens a database.

## Run the dispensing tests

```powershell
python -m unittest tests.test_dispensing -v
```

The tests include a successful multi-line dispense and a failed multi-line
dispense where a later line lacks stock. The latter verifies that earlier
stock deductions are rolled back and the prescription remains pending.

Test data uses fictional patient, prescriber, branch, and medicine values.
