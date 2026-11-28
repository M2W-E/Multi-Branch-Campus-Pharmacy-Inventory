"""Initialize or safely upgrade the database. Demo seeding is optional."""
import argparse
import sqlite3
from contextlib import closing
from pathlib import Path
from database import DATABASE_PATH, connect

SCHEMA_PATH = Path(__file__).with_name('schema.sql')
TABLES = ('Medicines','Branches','Stock','Prescriptions','Prescription_Lines','Authorised_Prescribers')


def initialize_database(database_path=DATABASE_PATH):
    """Add schema and protection triggers, preserving all existing records."""
    db_path = Path(database_path)
    with closing(connect(db_path)) as conn:
        try:
            conn.executescript('BEGIN IMMEDIATE;\n' + SCHEMA_PATH.read_text(encoding='utf-8'))
            for table, column in [('Medicines','medicine_code'), ('Branches','branch_id'),
                                  ('Prescriptions','prescription_id'), ('Authorised_Prescribers','prescriber_code')]:
                # These table and column names are fixed internal schema constants.
                sql = f"SELECT 1 FROM {table} WHERE {column} IS NULL OR trim({column},char(9)||char(10)||char(11)||char(12)||char(13)||' ')='' LIMIT 1"
                if conn.execute(sql).fetchone():
                    raise sqlite3.IntegrityError(f'{table} contains an invalid existing identifier; repair it before updating.')
            if conn.execute("SELECT 1 FROM Medicines WHERE unit_price IS NULL OR typeof(unit_price) NOT IN ('integer','real') OR unit_price<=0 OR unit_price>1.7976931348623157e308 LIMIT 1").fetchone():
                raise sqlite3.IntegrityError('Existing invalid medicine price; repair it before updating.')
            if conn.execute('PRAGMA foreign_key_check').fetchone():
                raise sqlite3.IntegrityError('Existing foreign key violation; repair it before updating.')
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    return db_path


def seed_database(database_path=DATABASE_PATH):
    """Seed only an empty database. Return False if any working data exists."""
    with closing(connect(database_path)) as conn:
        try:
            conn.execute('BEGIN IMMEDIATE')
            if any(conn.execute(f'SELECT 1 FROM {table} LIMIT 1').fetchone() for table in TABLES):
                conn.rollback()
                return False
            conn.executemany('INSERT INTO Medicines(medicine_code,name,unit_price,reorder_level,medicine_type) VALUES (?,?,?,?,?)', [
                ('MED-DEMO-001','Paracetamol 500mg',500,20,'ordinary'),
                ('MED-DEMO-002','Amoxicillin 250mg',1500,15,'ordinary'),
                ('MED-DEMO-003','Codeine Syrup 100ml',8000,10,'controlled')])
            conn.executemany('INSERT INTO Branches(branch_id,branch_name) VALUES (?,?)', [
                ('BR-MAIN','Main Campus Pharmacy'),('BR-SAT','Satellite Clinic Pharmacy')])
            conn.executemany('INSERT INTO Stock(medicine_code,branch_id,quantity) VALUES (?,?,?)', [
                ('MED-DEMO-001','BR-MAIN',50),('MED-DEMO-001','BR-SAT',20),
                ('MED-DEMO-002','BR-MAIN',30),('MED-DEMO-003','BR-MAIN',12)])
            conn.execute('INSERT INTO Authorised_Prescribers(prescriber_code) VALUES (?)', ('PRESC-DEMO-OK',))
            conn.execute('INSERT INTO Prescriptions(prescription_id,patient_id,branch_id,prescriber_code,status) VALUES (?,?,?,?,?)',
                         ('RX-DEMO-001','PAT-DEMO-001','BR-MAIN','PRESC-DEMO-OK','pending'))
            conn.executemany('INSERT INTO Prescription_Lines(prescription_id,medicine_code,quantity) VALUES (?,?,?)', [
                ('RX-DEMO-001','MED-DEMO-001',2),('RX-DEMO-001','MED-DEMO-002',1)])
            conn.commit()
            return True
        except Exception:
            conn.rollback()
            raise


def build_parser():
    parser = argparse.ArgumentParser(description='Initialize the CSC2105 pharmacy database.')
    parser.add_argument('--seed', action='store_true', help='Load fictional demo data only if database is empty.')
    parser.add_argument('--database', default=str(DATABASE_PATH), help='Target SQLite file.')
    return parser


def main():
    args = build_parser().parse_args()
    try:
        db = initialize_database(args.database)
        print(f'Database initialized: {db}')
        if args.seed:
            if seed_database(db):
                print('Fictional seed data loaded. Demo prescriber: PRESC-DEMO-OK')
            else:
                print('Seed skipped: database already contains records. No data overwritten.')
        return 0
    except (sqlite3.Error, OSError) as exc:
        print(f'Database initialization failed: {exc}')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
