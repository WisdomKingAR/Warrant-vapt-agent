# Warrant backend

FastAPI API for scope registration, gated runs, findings, evidence, approvals, reports, imports, debates and integration status. The main README has the setup.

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

The API prints the human approval token at startup. Open `http://127.0.0.1:8000/health` to check readiness. Set `DB_PATH` before starting to use a different database.

## Tests

```powershell
python -m pytest -q
```

Tests use their own temporary databases.
