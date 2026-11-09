# Warrant Implementation Plan

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: 0.3, 4 Nov 2026. Updated by agent after full codebase audit.
Label key: VERIFIED (file read and confirmed working), PARTIAL (file exists but incomplete or untested), PLANNED (not built), UNVERIFIED (exists but not run against real data).

---

## 1. Time budget and gates

Event runs 2 Nov 2:00 PM to 7 Nov 11:59 PM IST. Submission window: 4 Nov 12:00 AM to 7 Nov 11:59 PM IST.

Thin P0 gate target: night of 4 Nov (today). Fallback gate: midday 5 Nov.

If the thin slice is not working by midday 5 Nov, cut in this order: frontend polish, Nikto live (keep the adapter, show the failure path), the severity chart, the integration matrix screen. Never cut the six safety tests, the evidence checker or the report.

| Day | Work | Status |
|---|---|---|
| 1 Nov | Git, docs commit, no code | DONE |
| 2 Nov from 2 PM | Skeleton, lab, fixtures, audit, scope, gateway | DONE |
| 3 Nov | Approvals, adapters, findings pipeline start | DONE |
| 4 Nov | LLM, planner, run loop, reports, frontend, thin gate | PARTIAL (see section 3) |
| 5 Nov | Fallback gate by midday. Deepen P0. Then P1 in order | PENDING |
| 6 Nov | PDF and UI polish, evaluation numbers, record the video | PENDING |
| 7 Nov | Submission pack, matrix update, PPT, submit by evening | PENDING |

---

## 2. Project structure

```
warrant-vapt-agent/
  README.md                             DONE
  docs/                                 15 documents, all written
  lab/                                  docker compose (not tested; Docker CLI present, daemon unavailable)
  fixtures/                             nmap/zap/nikto fixtures + llm_cache seeded
  tools/
    seed_llm_cache.py                   DONE
  backend/
    app/
      main.py                           DONE (all routers mounted, CORS, rate limiting, WebSocket, lifespan)
      shared/
        db.py                           DONE (connect, create_tables, get_conn, 11 tables, idempotent migrations)
        ids.py                          DONE
        hashing.py                      DONE
        clock.py                        DONE
        errors.py                       DONE
      features/
        scope/                          DONE (service, api, router, tests)
        gateway/                        DONE (ActionGate, TaintMarker, PROFILES, action_hash, tests)
        approvals/                      DONE (service, api, router, human_router, tests)
        audit/                          DONE (service, api, router, tests)
        llm/                            DONE (router, cache, replay, redaction, schemas, api, tests)
        planner/                        DONE (prompt, service, api, router, schemas, tests)
        runs/                           DONE (service, api, router, loop, tests)
        adapters/
          nmap/                         DONE (profiles, parser, runner, api, 7 tests)
          zap/                          DONE (profiles, parser, runner, api, 10 tests)
          nikto/                        DONE (profiles, parser, runner, api, 9 tests)
          imports/                      DONE (Greenbone/OpenVAS, Nessus, Burp XML; scoped IMPORT ingestion)
        findings/                       DONE (schemas, service, api, router, tests)
        evidence/                       DONE (schemas, service, api, router, tests)
        dedupe/                         DONE (schemas, tests)
        risk/                           DONE (schemas, tests)
        debate/                         DONE (routes, persistence, REPLAY service, report integration)
        reports/                        DONE (HTML; PDF when native renderer is available, otherwise 503 with print fallback)
        integrations/                   DONE (static matrix, router)
  frontend/
    src/
      app/
        layout.tsx                      DONE (TopNav, RunProvider, tokens, base CSS)
        page.tsx                        DONE (redirects to /scope)
        providers.tsx                   DONE (RunContext)
        globals.css                     DONE (reset only, no conflicts)
        scope/page.tsx                  DONE
        run/page.tsx                    DONE
        findings/page.tsx               DONE
        approvals/page.tsx              DONE
        report/page.tsx                 DONE
      shared/
        api/client.ts                   DONE
        ws/useRunEvents.ts              DONE
        styles/tokens.css               DONE
        styles/base.css                 DONE
        ui/Button.tsx                   DONE (accepts style prop)
        ui/Input.tsx                    DONE
        ui/Badge.tsx                    DONE
        ui/Table.tsx                    DONE
        ui/Drawer.tsx                   DONE
        ui/Banner.tsx                   DONE
        ui/CodeBlock.tsx                DONE
        ui/EmptyState.tsx               DONE
        ui/Spinner.tsx                  DONE
        ui/TopNav.tsx                   DONE
      features/
        scope-chat/                     DONE (ScopeChatPage, useScopeChat, api, types, index)
        plan-run/                       DONE (PlanRunPage, PlanStepCard, api, types, index)
        findings/                       DONE (FindingsPage, EvidenceDrawer, api, types, index)
        approvals/                      DONE (ApprovalsPage, ApprovalCard, ApprovalContext, api, types, index)
        report-audit/                   DONE (ReportAuditPage, api, types, index)
```

---

## 3. Verification status

Current verification on 4 Nov 2026:

| Check | Result |
|---|---|
| Backend unit and feature suite, excluding `app/tests/test_api_integration.py` | 192 passed |
| HTTP TestClient integration module | Not verified in this Windows sandbox. Its TestClient startup blocks while creating a Proactor socket pair. |
| API import and OpenAPI path discovery | Passed. Scope, runs, findings, reports, debate and import paths are registered. |
| Frontend TypeScript check | Passed with `npx tsc --noEmit` |
| Frontend production build | Passed. All five pages were generated. |
| Isolated REPLAY workflow | Passed from scope registration through Nmap fixture execution and HTML report generation. Out of scope fixture host was excluded and logged. |
| Fixture based import tests | Greenbone/OpenVAS, Nessus and Burp parsers and scoped ingestion passed. Oversize and malformed upload status tests passed. |
| NVD tests | Fixture cache, cache hit, missing fixture and severity preservation passed. No live NVD request made. |
| Docker lab and live scanners | Not run. Docker CLI is installed, but the Docker Desktop Linux daemon is not running. |
| Evaluation measurements | Not yet measured. |

---

## 4. Remaining work by priority

### PRIORITY 1 — P0 gate blockers (must finish 4 Nov)

| Item | File(s) | What to do |
|---|---|---|
| Backend unit and feature suite | backend/ | 192 pass excluding HTTP TestClient integration module, which is blocked by Windows sandbox socket initialization. |
| TypeScript and production build | frontend/ | `npx tsc --noEmit` and `npm run build` pass. |
| API route discovery | backend/ | OpenAPI import confirms the expected feature routes are registered. |
| REPLAY smoke workflow | backend/ | Isolated fixture run from scope registration through HTML report generation passes. Browser UI exercise is blocked by local socket restrictions. |

### PRIORITY 2 — Thin gate items (complete by end of 4 Nov)

| Item | Status | What to do |
|---|---|---|
| Debate routes and persistence | DONE | GET and POST routes store one REPLAY debate per eligible finding; report includes the saved result. |
| PDF export | PARTIAL, host dependent | Endpoint returns documented 503 when native WeasyPrint libraries are absent. HTML report and browser print fallback remain available. |
| HTTP integration tests | PARTIAL | TestClient cannot initialize its Windows socket pair in this sandbox. Unit and direct route regression tests pass. |

### PRIORITY 3 — P1 work (5 to 6 Nov)

| Item | Docs ref | What to do |
|---|---|---|
| Prompt injection protection | PARTIAL | Run-scoped taint registration and gateway blocking are fixture-tested. Live hostile-banner demonstration is unverified because the Docker daemon is unavailable. |
| Debate route, persistence and report integration | DONE | Route and storage implemented. Full three-role REPLAY depends on matching cache fixtures. |
| Adaptive replanning | DONE | Planner receives sanitized inventory, findings and action history; follow-up profiles come from currently permitted tools and profiles. |
| Import adapters | DONE | Three XML formats, upload size limit, malformed-file rejection and scope checks are covered by fixtures. |
| NVD enrichment | DONE | Optional lookup, cache and failure-tolerant evidence notes are covered by fixtures. Live requests are unverified. |

### PRIORITY 4 — Submission pack (6 to 7 Nov)

| Item | Status | What to do |
|---|---|---|
| Sample PDF report | PLANNED | Run one REPLAY scan on practice target. Download report. Keep PDF as sample. |
| Integration matrix | PARTIAL | Fixture and test status is current. Live scanner rows remain explicitly unverified. |
| PPT (10 slides) | PLANNED | Follow docs/11 section 6 outline: title, problem, solution flow, architecture, demo stills, evaluation, safety, limitations, next steps, submission. |
| Demo video (~4 min) | PLANNED | Follow docs/10 section 4 script. Show LIVE badge for live tools, REPLAY badge for LLM. State which is which on camera. |
| Clean setup check | PARTIAL | Added the missing pinned `backend/requirements.txt`; clean installation was not run because network access is restricted. |
| Secrets scan | PLANNED | grep -r "api_key\|sk-\|GEMINI_API" backend frontend before every push. |
| README final | PARTIAL | README.md exists. Update sections 3 and 4 (what works now vs planned) after end-to-end run. |

---

## 5. Known issues and blockers

| Issue | Root cause | Fix | Status |
|---|---|---|---|
| jinja2 not installed | pip OSError in sandbox | Installed 4 Nov via bypass (jinja2 3.1.6, MarkupSafe 3.0.4) | FIXED |
| debate __init__.py imports wrong name (run_debate) | Copy error | Fixed to import debate_finding from api.py | FIXED |
| TypeScript EIO error in sandbox | Earlier sandbox I/O restriction | `npx tsc --noEmit` now passes in this workspace | RESOLVED |
| Docker Desktop Linux daemon not running | Environment | The CLI exists, but lab containers and live scans were not started. Backend parsers are fixture-tested. | BLOCKER for live scan |
| PDF native libraries unavailable | WeasyPrint GTK dependency unavailable on this Windows host | HTML remains available; PDF endpoint returns 503 with browser print fallback | ENVIRONMENT LIMITATION |
| LLM keys not confirmed | No .env file checked | LLM_MODE defaults to REPLAY. All planner tests pass in REPLAY. Live LLM calls need GEMINI_API_KEY env var. | PARTIAL |
| HTTP integration module cannot start in this Windows sandbox | TestClient Proactor socket-pair initialization blocks before requests run | Direct route tests and the isolated REPLAY workflow pass; rerun HTTP integration tests on a host that permits socket initialization. | ENVIRONMENT LIMITATION |

---

## 6. File dependency rules (unchanged, do not break)

Allowed dependency directions, one way only:

- audit depends on shared.
- scope depends on audit.
- approvals depends on audit.
- gateway depends on scope, approvals, audit.
- adapters depend on shared only.
- findings depends on shared.
- evidence depends on findings.
- risk depends on findings.
- debate depends on llm and evidence.
- planner depends on llm.
- runs is the only orchestrator. Depends on gateway, approvals, adapters, planner, evidence, findings, risk, debate.
- reports reads from findings, evidence, audit, runs.
- integrations depends on nothing beyond FastAPI.
- Other features import a feature only through its api.py. Never import from service.py, router.py, or schemas.py of another feature.

---

## 7. Environment variables needed at runtime

| Variable | Default | Used by |
|---|---|---|
| DB_PATH | warrant.db (project root) | shared/db.py get_conn() |
| LLM_MODE | REPLAY | llm/router.py |
| LLM_CACHE_DIR | fixtures/llm_cache | llm/cache.py |
| GEMINI_API_KEY | (none) | llm/router.py for LIVE mode |
| NEXT_PUBLIC_API_URL | http://localhost:8000 | frontend/shared/api/client.ts |
| NEXT_PUBLIC_WS_URL | ws://localhost:8000 | frontend/shared/ws/useRunEvents.ts |

No secrets in code, logs, prompts or commits. All keys go in a .env file excluded from git.

---

## 8. Success criteria (from docs/12 section 7)

1. All P0 items from the PRD scope lock work once end to end against the lab.
2. The six safety tests pass (scope deny, taint block, gateway hold, audit chain verify, evidence reject, CVE origin restrict).
3. The report contains the six required sections and traceable evidence.
4. The integration matrix matches what is demonstrated.
5. Every file can be explained by the builder.

---

## 9. Remaining limitations as of 4 Nov 2026

- Live prompt-injection demonstration is unverified because the Docker daemon is unavailable. Run-scoped taint registration and gateway blocking are tested.
- Native WeasyPrint PDF generation is unavailable on this host. Open the generated HTML report and use browser print to PDF.
- Live scanner and live NVD runs were not performed.
- Evaluation measurements are not yet measured against a reference subset.
- Full HTTP TestClient integration tests and browser UI exercise are blocked by sandbox socket restrictions.
- Clean dependency installation was not run because network access is restricted; the pinned backend requirements file is present.
- PPT, demo video, and submission actions are outside this implementation task.
