# Milestone 3 system test report

## Checkout and environment

On 1 December 2026, `final-system-testing` was clean at `2fd1907`, the same commit referenced by `final-integration` and the local `origin/final-integration` tracking ref. The audit used Windows, Python 3.13.15, SQLite 3.50.4 and Tk 8.6. The ignored local `pharmacy.sqlite3` already existed. Seed verification used a temporary file.

The baseline contains the integrated medicine and prescription classes, SQLite schema and repositories, branch inventory, transactional dispensing and cancellation, controlled-prescriber checks, and four Tkinter tabs. The automated suite verifies service behavior including rollback after a stock deduction, rollback on status-write failure, and competing dispensers. GUI inspection verified how the views call the facade. Interactive behavior is tracked separately in the [acceptance plan](../MEMBER6_TEST_PLAN.md).

## Automated results

Full runs used `python -B -m unittest discover -s tests -v` from the repository root. Durations come from `unittest`.

| Run | Tests | Duration | Exit code | Result |
|---|---:|---:|---:|---|
| Clean baseline | 192 | 6.828 s | 0 | OK, all passed |
| Follow-up on the documentation changes | 192 | 5.754 s | 0 | OK, all passed |
| With student-authored integration tests, before valuation correction | 200 | 12.615 s | 0 | OK, all passed |
| Valuation regression alone, before correction | 1 | 0.005 s | 1 | Reproduced rounding failure |
| Reporting tests after correction | 14 | 0.010 s | 0 | OK, all passed |
| Focused student-authored integration tests | 8 | 0.526 s | 0 | OK, all passed |
| Complete regression on `final-system-testing` | 201 | 6.211 s | 0 | OK, all passed |
| Latest complete regression on `milestones-1-2-completion` at `8b145ba` | 202 | 7.771 s | 0 | OK, all passed |

The latest count adds eight student-authored integration tests, one valuation regression and one SQLite reorder-level regression to the original 192 tests. Some passing tests in `test_integration_contracts.py` characterize historical implementations and gaps. The latest full console output is in [test_evidence.txt](test_evidence.txt).

## Student-reported GUI walkthrough

The student conducted the walkthrough on 1 December 2026 on `milestones-1-2-completion`. The exact commit used for the walkthrough and screenshot filenames were not supplied. Screenshots are stored separately. The [acceptance plan](../MEMBER6_TEST_PLAN.md) records the reported activities against the 16 scripted cases and lists the additional checks. The reported activities do not establish every scripted input or expected result.

| Manual observation still unverified | Related automated evidence |
|---|---|
| M09: second-line failure leaves both balances and pending status intact | `test_rollback_after_first_deduction` verifies service rollback. |
| M11: dispensing is rejected after cancellation | `test_cancelled_dispensing` verifies service rejection. |
| M12: the GUI includes rows exactly at the reorder level | `test_exact_reorder_threshold` verifies the SQLite-backed facade. |
| M14: a replenished row disappears without a manual refresh | `test_report_after_replenishment` verifies the facade's fresh result. The automatic refresh sequence still needs a GUI check. |
| M15: a stored zero balance appears in the low-stock report | `test_zero_quantity_report` verifies the SQLite-backed facade. |
| M16: the restarted app retains all planned records and report rows | `test_persistence_and_facade` and `test_restart_preserves_report` verify file reopening through the facade. |
| Additional check: oversized reorder-level rejection in the GUI | `test_reorder_level_sqlite_integer_limit` verifies rejection and an unchanged catalogue at the persistence boundary. |

## Readiness against the requested work

| Assessment area | Evidence and status |
|---|---|
| Integrated system and baseline | Verified at the named commit. The suite covers the domain, persistence, inventory, dispensing and reporting service. |
| End-to-end automated coverage | The eight student tests were reviewed and passed. Their assertions and coverage boundaries are recorded in the [test plan](../MEMBER6_TEST_PLAN.md). |
| Reporting verification | The service tests, disposable seed/demo check and facade integration tests cover threshold equality, zero quantity, filtering and live report changes after committed transactions. See the [reporting design](reporting_design.md). |
| Defect tracking and technical documentation | The valuation precision and SQLite reorder-level defects were corrected and retested. See the [defect log](defect_log.md). |
| Manual acceptance and screenshots | The student-reported walkthrough is recorded. Seven specific GUI observations remain unverified. Screenshots are held separately. |
| Reproducible setup and evidence | README includes setup, optional seeding, startup and test commands. The temporary seed and repeated-seed guard were exercised. The student reported an application restart. |
| Final submission verification | Automated verification is complete. Full manual acceptance remains open for the seven observations above. |

The repository supplied no official marking grid or sub-mark allocation. This checklist follows the requested Milestone 3 work areas.

## Authorship and AI assistance

The student authored all eight tests in `tests/test_system_integration.py` after receiving test-case guidance and conducted and reported the GUI walkthrough. OpenAI Codex audited the repository and Git history, reviewed those tests, assisted with the valuation and reorder-level fixes and their focused regressions, ran the automated suites, and reconciled the testing documentation with the student's report. Existing contribution and AI disclosures remain in the project documentation.
