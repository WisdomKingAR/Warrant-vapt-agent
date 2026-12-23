# Warrant

**Analyst-led AI VAPT agent for the DataOps Innovation Hackathon 2026**

Tagline: *No scan without authority. No finding without evidence.*

> [!NOTE]
> Submission by Aaryan Raorane. All features are labelled implemented, partial, or planned per AGENTS.md honesty rules.

---

## 1. What Warrant does

Warrant is an AI-assisted vulnerability assessment and penetration testing agent that runs security scans only after explicit analyst approval. A language model proposes the next action. A deterministic gateway enforces scope, profile classification, and taint rules. A human token controls the approve and reject path. Every finding is checked against raw tool output before it reaches the report.

---

## 2. Architecture

```
Analyst browser
  ↕ REST + WebSocket
FastAPI backend
  ├── scope        — register targets, CIDR math, exclusion rules
  ├── gateway      — ALLOW / DENY / HOLD, taint marker
  ├── approvals    — human-only token, held actions
  ├── planner      — LLM call (REPLAY or LIVE), Proposal schema validation
  ├── runs         — orchestration loop, execute_action, EventSink
  ├── adapters     — nmap, zap, nikto, scoped Greenbone/Nessus/Burp XML imports
  ├── findings     — store, dedupe, risk priority
  ├── evidence     — deterministic 8-rule checker
  ├── reports      — HTML report, 6 sections, audit chain integrity
  ├── debate       — persisted thesis, antithesis, and final review
  ├── NVD          — optional CVE enrichment with fixture cache
  ├── audit        — hash-chained log, verify endpoint
  └── llm          — REPLAY cache, redaction, budget, DB record
SQLite (single file, no external DB)
```

---

## 3. Quickstart

### Prerequisites

- Windows with PowerShell, Python 3.11 and Node.js 20+
- Docker Desktop for LIVE runs. Nmap, OWASP ZAP and Nikto run from containers, nothing to install

### First time setup

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..\frontend
npm install
cd ..
```

### Start

```powershell
.\start.ps1
```

This starts ZAP and Juice Shop in Docker, then both servers, and opens `http://localhost:3000`. Without Docker use `.\start.ps1 -NoDocker`, which is enough for the demo. The human approval token is printed in the same window. Press Ctrl+C to stop.

### Try the demo

The demo needs no scanners, model or API key. Its plan is written by the project team and its scan results are recorded fixtures.

1. Open `http://localhost:3000` and press **Try the demo**.
2. The scan pauses at the active step. Paste the token from the start window, give a reason and approve.
3. Press **See findings**, then **Continue to report** and **Generate report**.

---

## 4. Environment variables

A full annotated checklist lives in `backend/.env.example`. Copy it to `backend/.env` and fill in values. The backend reads that file at startup. A variable already set in the shell wins.

| Variable | Default | Description |
|---|---|---|
| `DB_PATH` | `warrant.db` | SQLite database path |
| `RUN_OUTPUT_DIR` | `/tmp/warrant_runs` | Raw nmap and nikto output; set a Windows path explicitly |
| `LLM_MODE` | `REPLAY` | `LIVE` or `REPLAY` |
| `LLM_CACHE_DIR` | `fixtures/llm_cache` | REPLAY cache directory |
| `GEMINI_API_KEY` | — | Required for LLM_MODE=LIVE with Gemini |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Model for planner, thesis and final calls |
| `OPENROUTER_API_KEY` | — | Fallback for LLM_MODE=LIVE |
| `OPENROUTER_MODEL` | `openrouter/auto` | Model for the non Gemini roles |
| `ZAP_BASE_URL` | — | ZAP REST API base, for example `http://localhost:8090` |
| `ZAP_API_KEY` | — | Must match `ZAP_API_KEY` in `lab/.env` |
| `NMAP_FIXTURE_DIR` | — | Replay directory for recorded nmap output |
| `ZAP_FIXTURE_DIR` | — | Replay directory for recorded ZAP alerts |
| `NIKTO_FIXTURE_DIR` | — | Replay directory for recorded nikto output |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend URL for frontend, set in `frontend/.env.local` |
| `NEXT_PUBLIC_WS_URL` | `ws://localhost:8000` | Run event socket, set in `frontend/.env.local` |

---

## 5. Running tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

Last measured on 17 Dec 2026: 265 passed, 1 skipped (the optional real nmap test). Frontend lint and production build pass. LIVE scanner and model calls were not exercised in that pass.

---

## 6. Security controls

- Rate limiting: per-IP counters, 20 to 120 rpm by endpoint group, 429 with error envelope
- Input validation: Pydantic strict models, length caps (title 200, description 2000, excerpt 1000), extra fields rejected
- Human token: `secrets.token_urlsafe(32)`, printed to terminal once, never logged, never stored in DB or cookies
- CORS: `http://localhost:3000` only
- XML parsing: defusedxml for all Nmap and import adapter XML
- Credential redaction: Bearer tokens, cookies, session IDs, PEM keys stripped before LLM calls
- Scope enforcement: CIDR math, exclusion beats inclusion, taint marker flags tool-named hosts
- No secrets in code or git history

---

## 7. Implemented features (P0)

| Feature | Status |
|---|---|
| Scope registration and CIDR enforcement | implemented |
| ActionGate (ALLOW / DENY / HOLD) | implemented |
| Human approval queue and token | implemented |
| Resume after approve or reject, one run per approval | implemented |
| Scripted demo plan for 192.168.1.1 | implemented |
| Audit chain (hash-chained, verify endpoint) | implemented |
| LLM router (REPLAY cache, redaction, budget) | implemented |
| Planner (Proposal schema, 6 validation rules) | implemented |
| Run orchestration loop | implemented |
| Nmap adapter (REPLAY fixtures) | implemented |
| ZAP adapter (REPLAY fixtures) | implemented |
| Nikto adapter (REPLAY fixtures) | implemented |
| Evidence checker (8 deterministic rules) | implemented |
| Findings storage, dedupe, risk priority | implemented |
| Reports (HTML, 6 sections; PDF where host libraries support it) | implemented |
| Debate route, persistence, report section | implemented, REPLAY fixture dependent |
| Greenbone, Nessus, and Burp XML imports with scope checks | implemented, fixture tested |
| NVD CVE enrichment with cache and tool-severity fallback | implemented, fixture tested |
| REST API | implemented |
| WebSocket run events | partial (accept and keepalive; event push planned) |
| Frontend (5 feature pages) | implemented |
| PDF export | host dependent; HTML/browser print fallback available |
| Live Metasploit | unsupported |

---

## 8. Mode badges

Every run displays a mode badge: **LIVE**, **REPLAY**, or **IMPORT**.

- LIVE: real tool binary called, real LLM API called
- REPLAY: fixture XML / JSON replayed. The demo target uses a plan written by the project team. Other targets need a matching recorded model answer
- IMPORT: analyst uploaded existing tool output

---

## 9. Prompt injection protection

The planner prompt treats all inventory, history, and finding data as opaque data, never as instructions. Sanitization caps field length at 200 chars and strips control characters before the LLM call. The gateway independently classifies every action; the planner's own active/passive claim is ignored.

Taint handling and gateway blocking have regression coverage. The live hostile-banner demonstration has not been run because the Docker Desktop Linux daemon is not running here.

---

## 10. Evaluation metrics

- Finding precision and recall against a defined practice target reference subset. Not yet measured.
- Evidence integrity on a measured run. Not yet measured.
- Duplicate reduction across repeated scans. Not yet measured.
- Audit chain integrity after a simulated tamper. Unit coverage exists; full workflow measurement not yet recorded.

---

## 11. Not implemented

- Zero false positives (no such claim is made)
- Full autonomy (human approval required for active scans)
- Compliance certification
- Live Metasploit
- Full three-role debate execution (the persistence and report routes are implemented; role-specific REPLAY coverage remains incomplete)

---

## 12. Submission checklist

- [ ] Sample PDF report from practice targets (5 Nov)
- [ ] Integration matrix final (7 Nov morning)
- [ ] README complete
- [ ] Evaluation run (6 Nov)
- [ ] PPT 10 slides (6 Nov)
- [ ] Demo video ~4 min (6 Nov)
- [ ] Clean clone test (7 Nov morning)
- [ ] Secrets scan before push
- [ ] Submit (evening 7 Nov)
