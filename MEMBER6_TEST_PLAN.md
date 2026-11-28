# System testing and documentation
All integration cases below are pending. Use fictional data and a disposable database. Record actual results, date, commit hash, pass/fail and screenshot references.

| Test | Expected result | Status |
|---|---|---|
| Add branch stock | Other branches unchanged | Pending |
| Restart app | Records persist | Pending |
| Valid dispensing | Correct stock reduction | Pending |
| Insufficient stock | Rejected, no changes | Pending |
| Unauthorized dispensing | Rejected | Pending |
| Failed multi-item transaction | No partial updates | Pending |
| Stock reaches threshold | Appears in low-stock report | Pending |
| Replenishment | Disappears from low-stock report | Pending |
| Branch filter | Only selected branch | Pending |
| CSV export | Matches report | Pending |
| Invalid GUI input | Clear error, no changes | Pending |

Reporting assumes quantity <= reorder level, prices in UGX and a fresh snapshot for each report. Confirm these assumptions and field mappings with the leader. Document defects and retest. Run `python -B -m unittest discover -s tests -v` after integration. Do not claim unexecuted tests passed.
