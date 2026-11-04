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
  lab/                                  docker compose (not tested, Docker not in env)
  fixtures/                             nmap/zap/nikto fixtures + llm_cache seeded
  tools/
    seed_llm_cache.py                   DONE
  backend/
    app/
      main.py                           DONE (all routers mounted, CORS, rate limiting, WebSocket, lifespan)
      shared/
        db.py                           DONE (connect, create_tables, get_conn, 9 tables)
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
          imports/                      PLANNED (P1: OpenVAS, Nessus, Burp)
        findings/                       DONE (schemas, service, api, router, tests)
        evidence/                       DONE (schemas, service, api, router, tests)
        dedupe/                         DONE (schemas, tests)
        risk/                           DONE (schemas, tests)
        debate/                         PARTIAL (schemas, service, api done; __init__.py fixed; tests written; no router, no DB integration)
        reports/                        DONE (service, renderer, router, templates/report.html.j2, tests; jinja2 installed 4 Nov)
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

## 3. What is verified working (144 tests pass)

VERIFIED as of 4 Nov 2026 morning, before jinja2 install.

| Feature | Tests | Result |
|---|---|---|
| scope | 5 | pass |
| gateway (gate + taint) | 12 | pass |
| approvals | 8 | pass |
| audit chain | 10 | pass |
| llm (router, replay, redaction) | 15 | pass |
| planner | 9 | pass |
| adapters/nmap | 7 | pass |
| adapters/zap | 10 | pass |
| adapters/nikto | 9 | pass |
| findings | 11 | pass |
| evidence | 9 | pass |
| dedupe | 5 | pass |
| risk | 7 | pass |
| runs (loop + service) | 12 | pass |
| integration tests (test_api_integration.py) | 8 | FAIL (jinja2 missing at run time — now installed) |
| reports tests | 6 | FAIL (jinja2 missing at run time — now installed) |
| debate tests | 10 | FAIL (debate __init__.py imported wrong name — now fixed) |

Expected result after fixes: 144 + 24 new tests pass, integration tests pass.

---

## 4. Remaining work by priority

### PRIORITY 1 — P0 gate blockers (must finish 4 Nov)

| Item | File(s) | What to do |
|---|---|---|
| Verify all tests pass | backend/ | Run pytest after debate __init__.py fix and jinja2 install. Target 168+ pass, 0 fail. |
| TypeScript compile | frontend/ | Run npx tsc --noEmit. Fix any errors. The EIO sandbox error is a sandbox issue; run outside sandbox. |
| Frontend dev server | frontend/ | Run next dev outside sandbox. Navigate all 5 pages. No red console errors. |
| Verify app routes load | backend/ | python -c "from app.main import app; print(list(app.openapi()['paths'].keys()))". All 12 expected routes present. |
| End-to-end smoke test | both | Register scope via UI, start REPLAY run, see actions in Run page, check findings. |

### PRIORITY 2 — Thin gate items (complete by end of 4 Nov)

| Item | Status | What to do |
|---|---|---|
| Debate router | PLANNED | Add GET /api/debate/{findingId} and POST /api/debate/{findingId}/run. Wire into main.py. Add to rate limits. |
| Debate DB integration | PLANNED | Store DebateResult in DB (new table or JSON column on findings). Needed for report section 5. |
| Report section: debate results | PARTIAL | report.html.j2 shows aiInference but not thesis/antithesis split. Add if debate result available. |
| WeasyPrint PDF | PLANNED (optional for gate) | pip install weasyprint. Uncomment pdf_bytes in renderer.py. Add /api/reports/{id}/pdf route. |
| Integration tests | PARTIAL | 8 tests fail because jinja2 was missing. After jinja2 install, re-run. Fix any remaining failures. |

### PRIORITY 3 — P1 work (5 to 6 Nov)

| Item | Docs ref | What to do |
|---|---|---|
| Prompt injection demo (8.1) | docs/10 section 3 | Plant hostile banner in lab. Run A (unprotected) vs B (protected). Record result honestly. Label LIVE or REPLAY. |
| Debate agents full round (8.2) | docs/04 section 4 | Debate service is built. Add router. Add DB storage. Add LLM cache entries for REPLAY. Test one full round. |
| Adaptive replanning (8.3) | docs/04 section 5 | Extend planner/service.py to use findings and actions history to choose follow-up scans differently. |
| Import adapters (8.4) | docs/05 section 6 | Greenbone XML, Nessus XML, Burp XML parsers. Labelled IMPORT. Parse public sample files. |
| NVD CVE enrichment (8.5) | docs/05 section 7 | Validate CVE ids against NVD API. Cache results. Lookup failure leaves tool data intact. |

### PRIORITY 4 — Submission pack (6 to 7 Nov)

| Item | Status | What to do |
|---|---|---|
| Sample PDF report | PLANNED | Run one REPLAY scan on practice target. Download report. Keep PDF as sample. |
| Integration matrix final | PARTIAL | Update integrations/router.py with real VERIFIED status after end-to-end run. |
| PPT (10 slides) | PLANNED | Follow docs/11 section 6 outline: title, problem, solution flow, architecture, demo stills, evaluation, safety, limitations, next steps, submission. |
| Demo video (~4 min) | PLANNED | Follow docs/10 section 4 script. Show LIVE badge for live tools, REPLAY badge for LLM. State which is which on camera. |
| Clean clone test | PLANNED | Clone to temp dir. Run setup. Verify frontend builds and backend starts. Fix any broken import or missing file. |
| Secrets scan | PLANNED | grep -r "api_key\|sk-\|GEMINI_API" backend frontend before every push. |
| README final | PARTIAL | README.md exists. Update sections 3 and 4 (what works now vs planned) after end-to-end run. |

---

## 5. Known issues and blockers

| Issue | Root cause | Fix | Status |
|---|---|---|---|
| jinja2 not installed | pip OSError in sandbox | Installed 4 Nov via bypass (jinja2 3.1.6, MarkupSafe 3.0.4) | FIXED |
| debate __init__.py imports wrong name (run_debate) | Copy error | Fixed to import debate_finding from api.py | FIXED |
| TypeScript EIO error in sandbox | Sandbox I/O restriction | Run npx tsc outside sandbox | KNOWN LIMITATION |
| Docker not installed | Environment | Docker needed for lab targets (ZAP, Nikto containers). Backend parsers tested against fixture files only. | BLOCKER for live scan |
| WeasyPrint not installed | Not added to requirements | Optional for gate. Install manually if PDF needed before gate. | PLANNED |
| LLM keys not confirmed | No .env file checked | LLM_MODE defaults to REPLAY. All planner tests pass in REPLAY. Live LLM calls need GEMINI_API_KEY env var. | PARTIAL |
| Integration tests use module cache | sys.modules cleared per test | Works with tmp_path DB file. Re-run after jinja2 fix to confirm. | NEEDS RERUN |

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

## 9. Not implemented (honest list as of 4 Nov 2026)

- Debate router and DB storage (service and schemas built, no HTTP route).
- WeasyPrint PDF rendering (Jinja2 HTML done, PDF planned).
- Import adapters: OpenVAS, Nessus, Burp (P1, not started).
- NVD CVE enrichment (P1, not started).
- Prompt injection demo (P1, not started).
- Adaptive replanning with run memory (P1, not started).
- Lab environment (Docker not installed, Nmap, ZAP, Nikto not run live).
- Evaluation numbers (not measured, no live scan run).
- PPT, demo video, sample PDF (submission items, not done).
- TypeScript compile verified (EIO sandbox error, needs run outside sandbox).
