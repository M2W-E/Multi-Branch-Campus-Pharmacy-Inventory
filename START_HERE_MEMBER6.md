# Member 6 guide
Install Python, Git and VS Code. Open Terminal > New Terminal in VS Code.
If not already cloned:
```
git clone https://github.com/M2W-E/Multi-Branch-Campus-Pharmacy-Inventory.git
cd Multi-Branch-Campus-Pharmacy-Inventory
code .
```
Run `git status`, `git fetch origin`, `git branch -a`. Ask the leader which baseline to use. Switch to that baseline and pull it before creating your branch with `git switch -c member6-reporting-testing`. If the branch already exists, switch to it instead. For a remote-only branch use `git switch --track origin/member6-reporting-testing`.
Extract this ZIP outside the repository. Copy reports.py, demo_reports.py, tests/test_member6_reports.py and MEMBER6_TEST_PLAN.md to matching locations in the repository. Do not overwrite existing files without approval.
Run:
```
python -B -m unittest discover -s tests -p "test_member6_reports.py" -v
python -B demo_reports.py
```
Expected: 13 tests OK, two low-stock records, one out-of-stock record, total value 17500 UGX. Screenshot tests, demo output and CSV. Do not commit generated CSV files.
```
git add reports.py demo_reports.py
git commit -m "feat: implement inventory reporting"
git add tests/test_member6_reports.py MEMBER6_TEST_PLAN.md
git commit -m "test: add reporting tests and system test plan"
git push -u origin member6-reporting-testing
```
Send leader branch link and screenshots. If Python is not recognised try py. Never force push. Explain StockRecord, ReportService, Decimal, branch filtering and the low-stock threshold. After integration map real repository rows to StockRecord, rerun reports with fresh data and execute the full test suite. Update the shared README with verified setup and launch commands after agreeing with the leader.
