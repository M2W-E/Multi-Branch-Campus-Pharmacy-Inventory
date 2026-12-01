# Multi-Branch-Campus-Pharmacy-Inventory
CSC2105 campus pharmacy system for managing medicines, branch stock, prescriptions, dispensing, and low-stock reporting. Built with Python, SQLite, and Tkinter.

## Database Setup

Run these commands from the repository root. Initialize the application's `pharmacy.sqlite3` database with:

    python init_db.py

To populate the default database with fictional demonstration data, use the following command while the database is empty. Seeding skips databases that already contain records.

    python init_db.py --seed

Start the application:

    python app.py

The app opens the default database and initializes its schema on startup. For a disposable seeded database and an exact acceptance walkthrough, follow the [Milestone 3 test plan](MEMBER6_TEST_PLAN.md).

## Automated Testing

Run the automated tests:

    python -B -m unittest discover -s tests -v

## Dependencies

Python 3.10 or newer with Tkinter available. SQLite and `unittest` are included in the Python standard library.

## Milestone 3 Verification

- [System test report](docs/system_test_report.md)
- [Automated test evidence](docs/test_evidence.txt)
- [Reporting design and scope](docs/reporting_design.md)
- [Defect log](docs/defect_log.md)
