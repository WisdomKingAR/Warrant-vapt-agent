# Warrant

A local vulnerability assessment tool that runs scanners from Docker and asks before it attacks.

**No scan without authority. No finding without evidence.**

You register what you are allowed to scan. Fixed rules choose each step. Anything that sends attacks or heavy traffic waits for your approval. Every finding has to be quoted from the raw tool output before it reaches the report.

Scan only systems you own or have written permission to test.

## How a scan works

1. **Target.** Type a web address or host and pick the tools. Nothing outside this scope is scanned.
2. **Scan.** Quiet steps run on their own. Nikto, the ZAP active scan and Nuclei stop and wait for you. A progress bar counts the real steps.
3. **Findings.** Results from different tools are merged, ranked and linked to their evidence.
4. **Report.** An HTML report with coverage, approvals, findings and rejected results.

| Order | Tool | What it does | Needs approval |
|---|---|---|---|
| 1 | Nmap | Open ports and services | No |
| 2 | WhatWeb | What the site is built with | No |
| 3 | ZAP passive | Reads pages without attacking | No |
| 4 | testssl.sh | Protocols and certificate, HTTPS only | No |
| 5 | Nikto | Known files and server settings | Yes |
| 6 | ZAP active | Test attacks | Yes |
| 7 | Nuclei | Known problem checks | Yes |

## Where AI is used, and where it is not

No model chooses what runs. The scan order is plain code in `backend/app/features/planner/rules.py`, so a scan needs no API key.

A language model only writes: the report summary and fix advice, an explanation of a finding, a second opinion, and filling the target form from a sentence. It gets capped and redacted finding fields, its answers are labelled, and it cannot change severity or status.

## Setup

You need Windows with PowerShell, Python 3.11, Node.js 20 or newer, and Docker Desktop for real scans.

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
cd ..\frontend
npm install
cd ..
```

If `py -3.11` is not found, use the full path of any Python 3.11 in its place.

For real scans, open `backend/.env` and set `ZAP_API_KEY` to any long random string. Then fetch the scanners once.

```powershell
docker compose -f lab/docker-compose.yml --profile tools pull --ignore-buildable
docker compose -f lab/docker-compose.yml --profile tools build whatweb capture
docker compose -f lab/docker-compose.yml run --rm nuclei -update-templates
```

## Run

```powershell
.\start.ps1
```

This starts ZAP, OWASP Juice Shop as a practice target on `http://localhost:3001`, an HTTPS copy on `https://localhost:3443`, the backend and the frontend, then opens `http://localhost:3100`. The approval token is printed in the same window. Press Ctrl+C to stop the two servers.

Warrant uses ports 3100 and 8100, so an app you want to scan can keep 3000 and 8000. To change them, run `.\start.ps1 -UiPort 4200 -ApiPort 9100`.

### Demo without Docker

```powershell
.\start.ps1 -NoDocker
```

Press **Try the demo**. It replays recorded scan results, so nothing is scanned and no key is needed. When it pauses, paste the token, give a reason and approve.

## Traffic recording

While a live step runs against a plain HTTP address, Warrant records what the scanner sends to it. Passwords, login headers, session cookies and secrets in web addresses become findings, with the values masked. Attack steps are recorded but not judged, because the passwords and tokens in them are the scanner's own.

Each step leaves two files in `RUN_OUTPUT_DIR`: `*_traffic.txt` (masked) and `*_traffic.pcapng`, which opens in Wireshark. **The pcapng is not masked**, so do not share it. Recording stops after 300 MB in one step, which an active scan can reach. HTTPS traffic cannot be read, replies are not judged, and your own browsing is not recorded.

## Your own model key

Scans need no key. For the writing features, open `backend/.env`, set `LLM_MODE=LIVE`, fill in one of these and restart.

| Provider | Lines to fill |
|---|---|
| Google Gemini | `GEMINI_API_KEY`, optionally `GEMINI_MODEL` |
| OpenRouter | `OPENROUTER_API_KEY`, optionally `OPENROUTER_MODEL` |
| OpenAI, Groq, Ollama and similar | `OPENAI_COMPATIBLE_BASE_URL`, `_API_KEY`, `_MODEL` |

A local Ollama needs no key, and the findings then never leave your machine. Only Gemini has been tried against a real service here.

## Settings

`backend/.env.example` lists every variable with a note. The main ones:

| Variable | Use |
|---|---|
| `ZAP_BASE_URL`, `ZAP_API_KEY` | The ZAP container |
| `RUN_OUTPUT_DIR` | Where raw scanner output is kept |
| `LLM_MODE` | `REPLAY` (recorded answers, default) or `LIVE` |
| `DB_PATH` | SQLite file |

## Safety design

- **Scope gate.** Every action is allowed, denied or held. Exclusions beat inclusions, and a host that only a tool named is refused.
- **Human approval.** Held steps need a token printed only in your terminal. The planner and the models have no route to it.
- **Evidence check.** Deterministic rules reject a finding whose excerpt or file hash does not match the raw output.
- **Audit chain.** Each decision is written to a hash chained log that can be verified.
- **Stop.** Stopping a scan removes its scanner containers and halts ZAP.
- **Local only.** Both servers listen on this machine.
- **Input handling.** Strict request models, rate limits, safe XML parsing, and redaction of tokens and cookies before any model call.

## Layout

```
backend/app/features   scope, gateway, approvals, planner, runs, adapters,
                       findings, evidence, reports, audit, llm, debate
frontend/src           Next.js screens for Target, Scan, Findings, Report
lab                    Docker Compose file for scanners and practice targets
fixtures               recorded outputs for tests and the demo
docs                   design records, see docs/README.md
```

## Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

On 24 Dec 2026: 310 passed, 1 skipped (a test that needs Nmap installed on the machine).

## Limits

- Tested only against local practice targets. It is not a certified or complete security test, and it can report false positives.
- Precision and recall have not been measured.
- Juice Shop can run out of memory under Nikto or Nuclei. Warrant warns when a target stops answering, and results for that step may be incomplete.
- A ZAP active scan that passes its time limit can be reported as done.
- Only Windows has been tried.
- Live run events over WebSocket are not built. The screen polls instead.
- PDF export depends on system libraries. Printing the HTML report always works.
- OpenVAS, Nessus and Burp are XML imports only, tested with sample files. Metasploit is unsupported.
- An address range gets no web scans. Register single hosts or URLs.

## Background

Built by Aaryan Raorane with AI coding tools. It began at the DataOps Innovation Hackathon 2026, and I have continued it as a personal project. The gateway design comes from TETHER, an earlier project of mine, rewritten here.
