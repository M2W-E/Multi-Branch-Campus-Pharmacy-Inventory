# Dispensing design

DispensingService creates pending prescriptions, reconstructs persisted domain
objects, dispenses branch stock and cancels pending prescriptions. It reuses
Prescription consolidation and lifecycle rules, medicine polymorphism,
transaction-aware repositories and InventoryService quantity validation and
guarded deduction. Invalid identifiers raise TypeError/ValueError; absent
records and business-rule failures raise ValueError. Database failures propagate
as SQLite errors for the existing GUI error handler.

## Transaction workflow

Each mutation owns one connection and begins BEGIN IMMEDIATE. Dispensing reloads
the header and lines, requires pending status, reads persisted authorised
prescribers, validates each consolidated quantity against SQLite's signed
64-bit limit, checks medicine authorization and branch stock, deducts each line,
and conditionally updates pending status to dispensed. Commit occurs only after
all steps succeed. Cancellation reloads and transitions pending status under the
same locking pattern. Creation validates references and saves header/lines in
one transaction. Read-only retrieval uses the repository's consistent snapshot.

ControlledMedicine.can_dispense receives the persisted allow-list and exact
prescriber code; OrdinaryMedicine uses its existing authorization behavior.
Creation does not require authorization or reserve stock. Authorization and
stock are evaluated at dispensing time.

Any exception rolls back all deductions and status changes, including failures
on later lines or the final status write. All owned connections close in finally
blocks. BEGIN IMMEDIATE serializes competing SQLite writers; guarded stock
updates additionally enforce sufficient quantity without allowing negative stock.

## Integration

Pharmacy exposes create_prescription(Prescription), get_prescription(id),
dispense_prescription(id), and cancel_prescription(id), delegating to its
DispensingService. Successful service calls return a Prescription domain object.
The GUI enables the existing buttons and uses the existing run_action error
handler. Save, dispense and cancellation attempts call on_change on success or
failure; app.py wires this to refresh_all for prescription, inventory and
low-stock reporting views. No other screens or persistence components changed.

## Verification

- python -m unittest discover -s tests -p test_dispensing.py -q:
  20 tests passed.
- python -m unittest discover -s tests -q:
  189 tests passed in one full-suite execution; no failures or skips reported.
- Historical snapshot tests were not modified.
- Tests use temporary file databases and fictional records, including real
  competing connections, rollback after deduction and final-write failure,
  persistence, integer boundaries, facade delegation and GUI refresh callbacks.

## Limitations and disclosure

GUI callbacks were tested with mocks; no interactive desktop test was performed.
SQLite uses the existing five-second lock timeout: prolonged external writes can
raise a database-lock error, with no automatic retry. Pending prescriptions do
not reserve stock. Cancellation does not reverse completed dispensing. Direct
repository writes remain trusted low-level operations outside this service's
business rules. AI assistance (OpenAI Codex) was used for implementation,
automated tests and this document; human review remains recommended.
