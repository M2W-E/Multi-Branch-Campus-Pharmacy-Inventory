# Milestone 3 defect log

Historical rows describe corrections already present in the `2fd1907` checkout. Commit IDs identify the evidence in the existing history.

| ID | Observed defect | Correction and verification | Status |
|---|---|---|---|
| H-01 | An old four-positional-argument prescription call could assign patient, branch and prescriber values to the wrong domain fields. The earlier GUI also treated selected prescription IDs as integers. | `fa65167` made `lines` keyword-only and added a regression test. `ec333ed` updated GUI construction to supply the correct fields, generate string IDs and look up selected IDs as strings. The constructor regression passes. The student reported successful multi-line dispensing in the current GUI. | Historical correction present |
| H-02 | Earlier startup called `seed_sample_data()` on the facade and selected `pharmacy.db`, while the integrated application uses the shared SQLite path and explicit demo setup. | `7942edf` switched startup to `Pharmacy(DATABASE_PATH)` and lets the facade initialize the schema. The app imports and the facade opens the seeded test path. The student reported running and restarting the GUI. Complete record-by-record persistence remains unverified. | Historical correction present |
| H-03 | Re-running the old demo seed could overwrite matching stock values and rebuild matching prescription lines. | The parent of `134be11` shows the stock upsert and line deletion. `134be11` added the nonempty-database guard. The seed preservation tests pass, and a repeated CLI seed in a temporary database reported that it skipped seeding. | Historical correction present |
| R-01 | At the default Decimal precision, quantity `9223372036854775807` and price `9999999999` produced `92233720359324386033145224190`. The exact product is `92233720359324386033145224193`. | `ReportService.valuation()` estimates sufficient precision for the filtered products and sum, then uses that precision inside `decimal.localcontext()`. The focused regression failed before the correction (exit `1`). Afterward it passed alongside all 14 reporting tests in 0.010 s and all 201 full-suite tests in 6.211 s (both exit `0`). It checks the exact branch value, a fractional mixed-branch total, Decimal return type and caller context. | Corrected and retested |
| R-02 | A reorder level of `2**63` passed domain validation but raised `OverflowError` during SQLite registration. | `e7f1497` added a repository check that raises `ValueError` above `9223372036854775807`. `test_reorder_level_sqlite_integer_limit` verifies the largest supported value and an unchanged catalogue after rejected registration, upsert and update. The regression passed in the latest 202-test run. | Corrected and retested automatically. GUI rejection and popup details are unverified. |

To retest R-01 from the repository root, run:

```powershell
python -B -m unittest discover -s tests -p test_member6_reports.py -k test_valuation_preserves_all_digits_and_caller_context -v
```

Record any additional manual finding with its scenario ID, date, commit and working-tree state, reproduction steps, expected and actual result, and the filename of evidence captured outside the repository.
