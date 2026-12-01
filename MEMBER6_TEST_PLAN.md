# Milestone 3 system test plan

Use fictional data and disposable SQLite files. Record the date, commit, working-tree state, actual result, outcome and evidence filenames for each run. The baseline and follow-up suite results are in the [system test report](docs/system_test_report.md).

## Student-authored integration tests

The eight tests in `tests/test_system_integration.py` use `unittest`, the `Pharmacy` facade and a fresh temporary SQLite file for each method. All eight passed in 0.526 s (exit `0`) in the focused run and in the latest 202-test regression suite.

| Area | Verified assertion |
|---|---|
| Complete workflow | Register two medicines, receive stock and dispense two lines. Status changes from pending to dispensed, both balances fall and both low-stock rows are returned. |
| Live report after dispensing | Quantity `8` at reorder level `5` is absent. Dispensing `4` makes the row appear on the same facade. |
| Report after replenishment | Quantity `4` at reorder level `5` appears. Receiving `10` raises the balance to `14` and removes the row. |
| Report after failed dispensing | An insufficient single-line request preserves stock, the report and pending status. The existing dispensing suite separately checks rollback after a first deduction. |
| Branch isolation in reports | The same medicine stays at `10` in `B2` after dispensing in `B1`. Only the `B1` row at `4` appears in the unfiltered report and the `B1` report, and the `B2` report is empty. |
| Report persistence | Reopening the same file preserves the report result, balance `4` and dispensed status. |
| Exact equality | Dispensing down to quantity `5` at reorder level `5` adds the row. The row was absent at `8`. |
| Zero stock | Dispensing the full balance leaves a persisted `0 / 5` row in the report and a dispensed prescription. |

The integration suite leaves three report cases open: a later-line failure, two different nonempty branch results, and zero at reorder level zero. The reopen test compares the two report results directly. The live dispensing test checks the exact row contents.

To repeat the focused and full runs:

```powershell
python -B -m unittest discover -s tests -p "test_system_integration.py" -v
python -B -m unittest discover -s tests -v
```

## Manual acceptance setup for Windows PowerShell

From the repository root, run these commands. Keep this PowerShell session open so the restart uses the same path. Each new run uses a new, empty database in the Windows temporary directory.

```powershell
$demoDb = Join-Path ([System.IO.Path]::GetTempPath()) ("csc2105-demo-" + [guid]::NewGuid().ToString("N") + ".sqlite3")
python -B init_db.py --database "$demoDb" --seed
python -B -c "import sys; from app import App; from pharmacy import Pharmacy; App(Pharmacy(sys.argv[1])).mainloop()" "$demoDb"
```

The seed command should print `Fictional seed data loaded`. Initial stock is `BR-MAIN` with `MED-DEMO-001` at `50`, `MED-DEMO-002` at `30` and `MED-DEMO-003` at `12`. `BR-SAT` has `MED-DEMO-001` at `20`. `RX-DEMO-001` starts pending for `PAT-DEMO-001` at `BR-MAIN`, with lines `MED-DEMO-001 × 2` and `MED-DEMO-002 × 1`. `PRESC-DEMO-OK` is the seeded authorized code.

Run the cases in order. For new prescriptions use **Prescriptions**, enter the listed patient, branch and prescriber, and use **Add line** after entering each medicine and quantity in the order given. Click **Save prescription**, dismiss the popup and locate the new row by patient ID. The app generates the prescription ID. Select the row before **Dispense selected** or **Cancel selected**. Use **Branches & Stock** for balances and **Low Stock Reports** for report rows. Capture rejection popups before dismissing them and capture resulting tables afterward. Save your screenshots outside the repository using the listed filename stems and a `.png` extension.

### Walkthrough record

The student reported conducting the GUI walkthrough on 1 December 2026 on `milestones-1-2-completion`. The exact commit for the walkthrough was not supplied. The planned inputs, expected results and screenshot stems below remain available for retesting. The record states only the level of detail the student confirmed. Screenshots are stored separately, and no filenames were supplied for this record.

| Case | Exact actions and fictional inputs | Expected result | Planned screenshot | Student-reported walkthrough |
|---|---|---|---|---|
| M01 Medicine registration | In **Medicines**, enter `MED-QA-001`, `Fictional Test Tablets`, price `750`, reorder `3`, controlled unchecked. Click **Save medicine**. | Success popup and one new `Ordinary` row with the entered values. | `M01-medicine` with the row visible after closing the popup. | Registration succeeded. |
| M02 Invalid price | Enter `MED-QA-BAD`, `Fictional Invalid Price`, price `-1`, reorder `3`, controlled unchecked. Click **Save medicine**. | **Not allowed** popup and no `MED-QA-BAD` row. | `M02-price-error` with the popup, then `M02-medicine-table` after dismissal. | Invalid price was rejected. |
| M03 Stock receipt | In **Branches & Stock**, receive `6` of `MED-QA-001` at `BR-MAIN`. | Success and the row `BR-MAIN / MED-QA-001 / 6`. | `M03-receipt` with the balance label and row. | Stock receipt succeeded. |
| M04 Branch isolation | Receive `2` of `MED-QA-001` at `BR-SAT`. | The same medicine shows `BR-MAIN` at `6` and `BR-SAT` at `2`. The seeded stock stays at its starting quantities. | `M04-branch-balances` showing both rows. | Branch isolation was checked. |
| M05 Successful multi-line dispensing | Select seeded `RX-DEMO-001` and click **Dispense selected**. | Status `dispensed`. Main balances become `MED-DEMO-001 = 48`, `MED-DEMO-002 = 29`. Satellite `MED-DEMO-001` remains `20`. | `M05-status` and `M05-balances`. | Multi-line dispensing succeeded. |
| M06 Authorized controlled dispensing | Create `PAT-QA-006` at `BR-MAIN` with `PRESC-DEMO-OK`, line `MED-DEMO-003 × 2`, then dispense it. | Status `dispensed`. Main `MED-DEMO-003` goes from `12` to `10`. | `M06-status` and `M06-balance`. | Authorized controlled dispensing succeeded. |
| M07 Unauthorized prescriber | Create `PAT-QA-007` at `BR-MAIN` with `PRESC-DEMO-NO`, line `MED-DEMO-003 × 1`, then attempt to dispense. | Popup says `Prescriber is not authorised for MED-DEMO-003.` The prescription stays `pending` and stock stays `10`. | `M07-auth-error`, `M07-pending`, `M07-balance`. | Unauthorized controlled dispensing was rejected. |
| M08 Insufficient stock | Create `PAT-QA-008` at `BR-SAT` with blank prescriber, line `MED-DEMO-001 × 21`, then attempt to dispense. | Popup says `Insufficient stock for MED-DEMO-001 at BR-SAT.` Status stays `pending` and Satellite balance stays `20`. | `M08-stock-error`, `M08-pending`, `M08-balance`. | Insufficient stock was rejected. |
| M09 Atomic rollback | Capture the starting Main balances `48` and `29`. Create `PAT-QA-009` at `BR-MAIN` with blank prescriber, adding `MED-DEMO-001 × 30` first and `MED-DEMO-002 × 30` second. Attempt to dispense. | The second line fails with `Insufficient stock for MED-DEMO-002 at BR-MAIN.` Status stays `pending` and Main balances are still `48` and `29`. The first medicine has enough stock for its line. | `M09-before`, `M09-second-line-error`, `M09-pending`, `M09-after`. | Rollback scenario covered. **Unverified:** second-line failure, both balances preserved and status still pending. |
| M10 Repeated dispensing | Select `RX-DEMO-001` again and click **Dispense selected**. | Pending-only rejection. The prescription remains `dispensed` and Main balances stay `48` and `29`. | `M10-repeat-error`, `M10-status`, `M10-balances`. | Repeated dispensing was rejected. |
| M11 Cancellation | Create `PAT-QA-011` at `BR-MAIN` with blank prescriber, line `MED-QA-001 × 1`. Select its pending row and click **Cancel selected**. Reselect it and attempt to dispense. | Status `cancelled`, then pending-only rejection. Main `MED-QA-001` stays at `6`. | `M11-cancelled`, `M11-dispense-error`, `M11-balance`. | Cancellation covered. **Unverified:** rejection of a subsequent dispensing attempt. |
| M12 Low-stock report | Open **Low Stock Reports**, choose **All branches**, click **Refresh report**. | Three rows show `BR-MAIN / MED-DEMO-003 / 10 / 10`, `BR-SAT / MED-DEMO-001 / 20 / 20` and `BR-SAT / MED-QA-001 / 2 / 3`, where the last two fields are quantity and reorder level. | `M12-all-low-stock` showing rows and count. | Low-stock reporting covered. **Unverified:** inclusion of rows at exact reorder-level equality. |
| M13 Branch filtering | Change **Select branch** to `BR-MAIN`, then `BR-SAT`. | Main shows only `MED-DEMO-003` at `10 / 10`. Satellite shows only `MED-DEMO-001` at `20 / 20` and `MED-QA-001` at `2 / 3`. | `M13-main` and `M13-satellite` showing both selections. | Branch filtering was checked. |
| M14 Replenishment | Set report filter to `BR-MAIN`; switch to **Branches & Stock** and receive `1` of `MED-DEMO-003` at `BR-MAIN`. Return to the report without pressing refresh. | Stock shows `11`. Main remains selected and shows zero low-stock rows. Satellite still has its two rows. | `M14-received` and `M14-main-report` showing the selected branch and zero count. | Replenishment covered. **Unverified:** automatic removal of the row without pressing Refresh report. |
| M15 Zero-stock reporting | Create and dispense `PAT-QA-015` at `BR-SAT` with blank prescriber, line `MED-QA-001 × 2`. Check stock and the Satellite report. | Status `dispensed`. Existing Satellite stock row shows `0`; the low-stock report shows it at `0 / 3`. | `M15-status`, `M15-stock-zero`, `M15-report-zero`. | **Unverified:** zero-quantity stock row and its appearance in the low-stock report. |
| M16 Persistence after restart | Close the window. Repeat the last PowerShell launch command with the same `$demoDb`. Reopen each relevant tab and choose `BR-SAT` in the report. | `MED-QA-001` remains registered. Main Codeine is `11`; Satellite `MED-QA-001` is `0`. `RX-DEMO-001` is `dispensed`, `PAT-QA-011` is `cancelled`, and Satellite still reports `MED-QA-001` at `0 / 3`. | `M16-medicine`, `M16-stock`, `M16-statuses`, `M16-report`. | Restart persistence checked. **Unverified:** persistence of the complete planned set of medicine, stock, prescription statuses and report rows. |

For every case, record actual results even if they differ from the expected values. Keep the disposable database if it is needed for a defect investigation.

### Additional walkthrough activities

| Activity | Student-reported walkthrough |
|---|---|
| Branch registration | Registration succeeded. |
| Duplicate medicine | Duplicate registration was rejected. |
| Invalid stock | Invalid stock receipt was rejected. |
| Oversized reorder level | Case included. **Unverified:** GUI rejection, the SQLite-limit message and the unchanged catalogue. See R-02 in the [defect log](docs/defect_log.md) for automated evidence. |
