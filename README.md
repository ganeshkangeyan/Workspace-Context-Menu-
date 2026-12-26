# VEXcode — Workspace context menu tests

Playwright + pytest tests for the right-click menu on an empty spot of the VEXcode **Blocks** workspace:
- Undo and Redo (also from the keyboard and the toolbar)
- Clean up Blocks
- Delete Block(s)
- Add Note, and a note's own menu

The same tests run on VEXcode V5, IQ, EXP, GO and 123. The cases are listed in [TEST_CASES.md](TEST_CASES.md).

## Setup (Windows)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m playwright install chromium
```

## Run

The tests always run in a **visible** browser: Cloudflare in front of the VEXcode sites blocks headless Chrome. On Linux CI, use `xvfb-run`.

```powershell
.venv\Scripts\python -m pytest                       # V5, slowed down so you can watch
```

```powershell
$env:VEX_SLOWMO = "1"; .venv\Scripts\python -m pytest   # full speed
```

```powershell
.venv\Scripts\python -m pytest -m notes              # one area: menu, undo_redo, clean_up, delete_blocks, notes
```

```powershell
.venv\Scripts\python -m pytest --cases=CM-05,CM-43a   # only these cases; --skip-cases leaves cases out
```

```powershell
.venv\Scripts\python -m pytest --base-url=https://codeiq.vex.com/
```

```powershell
.venv\Scripts\python tools\run_ci.py --sites=v5,iq   # one HTML + JUnit report per site, in reports\
```

`run_ci.py` and the Jenkins build page have the same choices: `--cases` and `--skip-cases` (Jenkins: `CASES`, `SKIP_CASES`).

For a test build whose URL doesn't show the product, add `--site=v5|123|go|exp|iq`.

**A test site that asks for a username and password** (such as `https://test-codeexp.vex.com/`): create `vexcode_test_sites.env` in your user folder (`C:\Users\<you>\`) with the two lines below. Runs from a terminal and from Jenkins on the same account use it. Never put it in Git.

```
VEX_SITE_USER=
VEX_SITE_PASSWORD=
```

## When a test fails

- **The HTML report** (`--html=...`, or the one `run_ci.py` writes) has a screenshot of the failure.
- **`test-results/`** has a Playwright trace of the failed test. Open it with `.venv\Scripts\python -m playwright show-trace <path>\trace.zip` to step through the test.
- **xfailed** is a known VEX bug that is still there (CM-36, CM-40, CM-43a). An **XPASS(strict)** failure means VEX fixed it: remove the `xfail` marker.
