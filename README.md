# Multi-Branch-Campus-Pharmacy-Inventory
Campus pharmacy system for managing multi-branch inventory, prescriptions, and dispensing. Built with Python, SQLite, and Tkinter for Uganda Christian University Health Services.

## Database Setup

Initialize the SQLite database:

    python init_db.py

Load optional fictional demonstration data:

    python init_db.py --database member2_demo.sqlite3 --seed

## Database Testing

Run the automated tests:

    python -B -m unittest discover -s tests -v

## Dependencies

Python 3.10 or newer.
SQLite is included in the Python standard library.
