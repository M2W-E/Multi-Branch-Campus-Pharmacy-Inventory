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
| Final complete regression suite | 201 | 6.211 s | 0 | OK, all passed |

The final count includes eight student-authored integration tests and one valuation regression added to the original 192 tests. Some passing tests in `test_integration_contracts.py` characterize historical implementations and gaps. The focused and final full console output is in [test_evidence.txt](test_evidence.txt).

## Readiness against the requested work

| Assessment area | Evidence and status |
|---|---|
| Integrated system and baseline | Verified at the named commit. The suite covers the domain, persistence, inventory, dispensing and reporting service. |
| End-to-end automated coverage | The eight student tests were reviewed and passed. Their assertions and coverage boundaries are recorded in the [test plan](../MEMBER6_TEST_PLAN.md). |
| Reporting verification | The service tests, disposable seed/demo check and facade integration tests cover threshold equality, zero quantity, filtering and live report changes after committed transactions. See the [reporting design](reporting_design.md). |
| Defect tracking and technical documentation | Historical corrections trace to commits. The valuation precision defect was corrected and retested. See the [defect log](defect_log.md). |
| Manual acceptance and screenshots | All 16 cases are pending student execution. Use the expected results and screenshot filenames in the test plan. |
| Reproducible setup and evidence | README includes setup, optional seeding, startup and test commands. The temporary seed and repeated-seed guard were exercised. GUI launch and restart evidence are pending. |
| Final submission verification | Automated evidence is recorded. Manual results and screenshot filenames are pending student execution. |

The repository supplied no official marking grid or sub-mark allocation. This checklist follows the requested Milestone 3 work areas.

## Authorship and AI assistance

The student authored all eight tests in `tests/test_system_integration.py` after receiving test-case guidance. OpenAI Codex audited the repository and Git history, reviewed those tests, corrected the valuation calculation, added its focused regression, ran the automated suites and updated Milestone 3 documentation and evidence. Interactive checks and screenshots remain pending student execution.
