# Member 2 — Final database corrections (no Codex required)

## 1. Open your existing project

Open VS Code, select Terminal > New Terminal. Run these commands one at a time:

```bash
git status
git fetch origin
git branch -a
```

If you have uncommitted changes, do not discard them; save your work or ask the leader for help. If your branch exists locally, switch to it:

```bash
git switch member2-database-persistence
```

If it is remote-only, use `git switch --track origin/member2-database-persistence` instead. Once on the correct branch and clean:

```bash
git pull --ff-only origin member2-database-persistence
git status
git log -1 --oneline
```

The package was prepared against commit `b5911057033b8d13d2d4c1973178732aa0ae7a9a`. If the branch has newer changes, ask the leader to compare them before replacing files. Do not force-push or reset your branch.

## 2. Extract and copy the files

Extract the ZIP into a temporary folder, not directly over your repository. Make a backup copy of the current repository folder and any existing SQLite database before copying. Close the running pharmacy application first.

Copy these five Python/SQL files into the root of your repository. Replace the old versions when Windows asks:

- database.py
- repositories.py
- schema.sql
- init_db.py
- price_storage.py

Copy `tests/test_database_corrections.py` into the existing tests folder. Copy `tests/test_price_storage.py` there as well (it is unchanged from the previous guide). **Keep `tests/test_member2_persistence.py` and all other existing tests. Do not delete them.** Copy `docs/database_design.md` into the docs folder, creating that folder if necessary. Copy `.gitignore` to the root if one does not exist; otherwise append the missing ignore patterns to the existing file. Keep your README and original START_HERE.md. You do not need to copy this instruction file or the supplied test evidence into the repository.

The corrected repositories retain the existing public interfaces except that save_prescription and save_prescription_header now reject duplicate IDs rather than silently replacing a prescription, and update_prescription_status allows only pending-to-terminal changes. Inform the leader of these changes.

## 3. Test the code

In the VS Code terminal (repository root):

```bash
python --version
python -B -m unittest discover -s tests -p "test_database_corrections.py" -v
python -B -m unittest discover -s tests -p "test_price_storage.py" -v
python -B -m unittest discover -s tests -p "test_member2_persistence.py" -v
python -B -m unittest discover -s tests -v
```

The first two suites contain 19 and 2 tests respectively. The original suite had 25 test methods in the reviewed branch, so 46 tests are expected if that suite is unchanged and no other tests are present. Report actual counts. If a test fails, send the full error to the leader rather than deleting or weakening it. These commands use temporary test databases, not the live database.

## 4. Verify initialization and safe seeding

Use a fresh disposable filename (if it already exists, use a different name):

```bash
python init_db.py --database member2_verify.sqlite3
python init_db.py --database member2_verify.sqlite3 --seed
python init_db.py --database member2_verify.sqlite3 --seed
```

The second seed call should print that the database already contains records and no data was overwritten. Do not initialize a production/working database without a backup. The initializer refuses existing invalid primary identifiers, prices or broken foreign keys rather than deleting them. Ask the leader to resolve any such data before continuing.

## 5. Record evidence

Capture screenshots of the successful test summary and the two seed operations. Open docs/database_design.md and fill in the actual local test results, date and tester. Read and understand the changes before committing. All example data is fictional. Disclose ChatGPT assistance.

## 6. Commit and push

First check your Git identity and changes:

```bash
git config user.name
git config user.email
git status
git diff --check
```

Only after verifying the code and results, stage the named files:

```bash
git add database.py repositories.py schema.sql init_db.py price_storage.py .gitignore
git commit -m "fix(database): integrate price validation and protect persisted records"
git add tests/test_database_corrections.py tests/test_price_storage.py
git commit -m "test(database): cover price persistence lifecycle and safe reseeding"
git add docs/database_design.md
git commit -m "docs(database): document schema transaction rules and verified tests"
git push -u origin member2-database-persistence
git status
git log --oneline -5
```

If a command says there is nothing to commit, do not create an empty commit. If push is rejected, do not force-push: ask the leader to review. Do not stage the ZIP, temporary databases, backups or secrets. Do not merge into main. If your existing PR is open, pushing to the same branch will update it.

## 7. Send the leader

Send your branch URL, actual test summary, screenshots, latest commit hash and any remaining problems. Review with the leader before integration.

**Scope:** This package is a tested standalone correction for the reviewed Member 2 code. It does not implement Member 4's stock deduction/authorization transaction, Member 5's GUI or the full group integration. The original 25 tests and full live application must still be run locally. GitHub has not been modified by ChatGPT.
