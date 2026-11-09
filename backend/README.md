# Warrant backend

FastAPI API for scope registration, gated runs, findings, evidence, approvals, reports, imports, debates, and integration status. `docs/12-implementation-plan.md` records verified behavior and current limits.

## Start locally

From the repository root in PowerShell:

```powershell
cd backend
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:LLM_MODE = "REPLAY"
python -m uvicorn app.main:app --reload --port 8000
```

The API prints the human approval token at startup. Open `http://127.0.0.1:8000/health` to check readiness. Set `DB_PATH` before starting if the default `warrant.db` is not the desired database. The repository's untracked local database is user data and must not be deleted or replaced.

## Tests

```powershell
python -m pytest -q
```

Tests use isolated databases. See the implementation plan for environment-specific checks that cannot run on some Windows sandboxes.
