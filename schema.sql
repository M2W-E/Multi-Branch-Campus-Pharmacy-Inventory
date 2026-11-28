-- Core campus pharmacy schema. Existing databases are preserved.
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS Medicines (
    medicine_code TEXT PRIMARY KEY NOT NULL CHECK (trim(medicine_code) <> ''),
    name TEXT NOT NULL CHECK (trim(name) <> ''),
    unit_price NUMERIC NOT NULL CHECK (typeof(unit_price) IN ('integer','real') AND unit_price > 0 AND unit_price <= 1.7976931348623157e308),
    reorder_level INTEGER NOT NULL CHECK (typeof(reorder_level) = 'integer' AND reorder_level >= 0),
    medicine_type TEXT NOT NULL CHECK (medicine_type IN ('ordinary','controlled'))
);
CREATE TABLE IF NOT EXISTS Branches (
    branch_id TEXT PRIMARY KEY NOT NULL CHECK (trim(branch_id) <> ''),
    branch_name TEXT NOT NULL CHECK (trim(branch_name) <> '')
);
CREATE TABLE IF NOT EXISTS Stock (
    stock_id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_code TEXT NOT NULL REFERENCES Medicines(medicine_code) ON UPDATE CASCADE ON DELETE RESTRICT,
    branch_id TEXT NOT NULL REFERENCES Branches(branch_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    quantity INTEGER NOT NULL CHECK (typeof(quantity) = 'integer' AND quantity >= 0),
    UNIQUE (medicine_code, branch_id)
);
CREATE TABLE IF NOT EXISTS Prescriptions (
    prescription_id TEXT PRIMARY KEY NOT NULL CHECK (trim(prescription_id) <> ''),
    patient_id TEXT NOT NULL CHECK (trim(patient_id) <> ''),
    branch_id TEXT NOT NULL REFERENCES Branches(branch_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    prescriber_code TEXT,
    status TEXT NOT NULL CHECK (status IN ('pending','dispensed','cancelled'))
);
CREATE TABLE IF NOT EXISTS Prescription_Lines (
    line_id INTEGER PRIMARY KEY AUTOINCREMENT,
    prescription_id TEXT NOT NULL REFERENCES Prescriptions(prescription_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    medicine_code TEXT NOT NULL REFERENCES Medicines(medicine_code) ON UPDATE CASCADE ON DELETE RESTRICT,
    quantity INTEGER NOT NULL CHECK (typeof(quantity) = 'integer' AND quantity > 0)
);
CREATE TABLE IF NOT EXISTS Authorised_Prescribers (
    prescriber_code TEXT PRIMARY KEY NOT NULL CHECK (trim(prescriber_code) <> '')
);
-- Triggers also protect databases created using the original schema, since
-- CREATE TABLE IF NOT EXISTS does not change existing table definitions.
CREATE TRIGGER IF NOT EXISTS guard_medicines_id_insert
BEFORE INSERT ON Medicines
WHEN NEW.medicine_code IS NULL OR trim(NEW.medicine_code, char(9)||char(10)||char(11)||char(12)||char(13)||' ') = ''
BEGIN SELECT RAISE(ABORT, 'Identifier must not be null or blank'); END;
CREATE TRIGGER IF NOT EXISTS guard_medicines_id_update
BEFORE UPDATE ON Medicines
WHEN NEW.medicine_code IS NULL OR trim(NEW.medicine_code, char(9)||char(10)||char(11)||char(12)||char(13)||' ') = ''
BEGIN SELECT RAISE(ABORT, 'Identifier must not be null or blank'); END;
CREATE TRIGGER IF NOT EXISTS guard_branches_id_insert
BEFORE INSERT ON Branches
WHEN NEW.branch_id IS NULL OR trim(NEW.branch_id, char(9)||char(10)||char(11)||char(12)||char(13)||' ') = ''
BEGIN SELECT RAISE(ABORT, 'Identifier must not be null or blank'); END;
CREATE TRIGGER IF NOT EXISTS guard_branches_id_update
BEFORE UPDATE ON Branches
WHEN NEW.branch_id IS NULL OR trim(NEW.branch_id, char(9)||char(10)||char(11)||char(12)||char(13)||' ') = ''
BEGIN SELECT RAISE(ABORT, 'Identifier must not be null or blank'); END;
CREATE TRIGGER IF NOT EXISTS guard_prescriptions_id_insert
BEFORE INSERT ON Prescriptions
WHEN NEW.prescription_id IS NULL OR trim(NEW.prescription_id, char(9)||char(10)||char(11)||char(12)||char(13)||' ') = ''
BEGIN SELECT RAISE(ABORT, 'Identifier must not be null or blank'); END;
CREATE TRIGGER IF NOT EXISTS guard_prescriptions_id_update
BEFORE UPDATE ON Prescriptions
WHEN NEW.prescription_id IS NULL OR trim(NEW.prescription_id, char(9)||char(10)||char(11)||char(12)||char(13)||' ') = ''
BEGIN SELECT RAISE(ABORT, 'Identifier must not be null or blank'); END;
CREATE TRIGGER IF NOT EXISTS guard_authorised_prescribers_id_insert
BEFORE INSERT ON Authorised_Prescribers
WHEN NEW.prescriber_code IS NULL OR trim(NEW.prescriber_code, char(9)||char(10)||char(11)||char(12)||char(13)||' ') = ''
BEGIN SELECT RAISE(ABORT, 'Identifier must not be null or blank'); END;
CREATE TRIGGER IF NOT EXISTS guard_authorised_prescribers_id_update
BEFORE UPDATE ON Authorised_Prescribers
WHEN NEW.prescriber_code IS NULL OR trim(NEW.prescriber_code, char(9)||char(10)||char(11)||char(12)||char(13)||' ') = ''
BEGIN SELECT RAISE(ABORT, 'Identifier must not be null or blank'); END;
CREATE TRIGGER IF NOT EXISTS guard_medicine_price_insert
BEFORE INSERT ON Medicines
WHEN NEW.unit_price IS NULL OR typeof(NEW.unit_price) NOT IN ('integer','real') OR NEW.unit_price <= 0 OR NEW.unit_price > 1.7976931348623157e308
BEGIN SELECT RAISE(ABORT, 'Price must be finite and positive'); END;
CREATE TRIGGER IF NOT EXISTS guard_medicine_price_update
BEFORE UPDATE ON Medicines
WHEN NEW.unit_price IS NULL OR typeof(NEW.unit_price) NOT IN ('integer','real') OR NEW.unit_price <= 0 OR NEW.unit_price > 1.7976931348623157e308
BEGIN SELECT RAISE(ABORT, 'Price must be finite and positive'); END;
CREATE TRIGGER IF NOT EXISTS guard_prescription_terminal_status
BEFORE UPDATE OF status ON Prescriptions
WHEN OLD.status IN ('dispensed','cancelled') AND NEW.status <> OLD.status
BEGIN SELECT RAISE(ABORT, 'Terminal prescriptions cannot change status'); END;
