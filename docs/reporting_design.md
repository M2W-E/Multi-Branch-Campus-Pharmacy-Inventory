# Reporting design

`Pharmacy.low_stock(branch_id=None)` reads persisted stock joined to medicine data on each call. It maps branch ID, medicine code, quantity, reorder level and unit price into `StockRecord` objects, then returns `(branch_id, medicine_code, name, quantity, reorder_level)` rows from `ReportService.low_stock`. The Reports tab calls the facade through **Refresh report**, when the branch selection changes, and when the application refreshes all views after an inventory or prescription action. The read uses a new SQLite connection and sees committed balances.

| Feature | Semantics and access |
|---|---|
| Low stock | `quantity <= reorder_level`. All branches or one exact branch ID. Available in the GUI and through the facade and service. |
| Zero stock | An existing stock row at zero appears in the GUI low-stock result, including at reorder level zero. `ReportService.out_of_stock()` provides a separate zero-only list. The stock join omits medicine/branch pairs that have never had a stock row. |
| Inventory listing | `ReportService.inventory()` sorts by branch and medicine and supports an optional exact branch filter. **Branches & Stock** shows a separate inventory table wired to `Pharmacy.list_stock()`. |
| Inventory valuation | `ReportService.valuation()` sums quantity times unit price in UGX with `Decimal`. It accepts an optional branch and increases precision within a local context to accommodate large and fractional values while preserving the caller's context. See the [defect log](defect_log.md). |
| Branch summary | `ReportService.branch_summary()` groups the supplied records by branch and returns units, low-stock count, zero-stock count and value. A branch without supplied stock records is omitted. The GUI shows a count of rows in the current low-stock report. |
| CSV | `ReportService.export_csv(path, branch=None)` writes inventory rows as UTF-8 with headers `branch,medicine,quantity,reorder_level,unit_price`. Filtering uses the supplied branch. The caller supplies the output path. |

Valuation, branch summaries, zero-only reporting and CSV export are service methods. The GUI has no controls for those service operations. `ReportService` copies its input into a tuple and operates on that snapshot. The facade constructs a fresh snapshot for each low-stock request.

## Verification

The 14 tests in `tests/test_member6_reports.py` cover the in-memory service, including threshold equality, zero stock, filtering, valuation, a branch-summary field and branch-filtered CSV. The valuation regression checks a large product and a fractional total. A temporary seeded SQLite database also returned `BR-SAT / MED-DEMO-001` at `20 / 20` through the facade. Running `demo_reports.py` from a temporary directory produced a total value of `17500`, two low-stock rows, one zero-stock row, summaries for Jinja and Main, and a CSV with a header and three inventory rows. The [test plan](../MEMBER6_TEST_PLAN.md) records the live SQLite integration results and pending GUI verification.
