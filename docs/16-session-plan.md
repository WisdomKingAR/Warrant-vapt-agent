# Warrant session plan

Written by the coding agent before the Stage 2 time gate. This plan describes the work, it is not a status report. Nothing in it is implemented. Version: draft, 2 Nov 2026.

Authority order used while writing: hackathon rules and problem statement facts as reported in the docs, then the docs, then nothing else.

---

## 1. What I am building, in under 200 words

Warrant is a locally run web application that helps an authorized security analyst coordinate vulnerability scanning. The analyst types a request and registers what is in scope. A planner LLM proposes exactly one next action at a time, with a reason. Deterministic code, not the model, decides everything consequential: the scope registry rejects unregistered targets, the ActionGate classifies each action from a fixed profile table and returns ALLOW, DENY or HOLD, and anything held waits for a human approval that agent code cannot reach. Approved actions run as Nmap, ZAP or Nikto scans run by plain code that stores raw output with its sha256. Findings are parsed into one schema, and a deterministic evidence checker rejects any excerpt or CVE id that is not really in the raw output. Findings merge across tools without hiding distinct assets, rank by a published formula with visible inputs, and render into a PDF with six fixed sections. Every decision lands in a hash chained audit trail with a verify function. P0 only. Nothing P1 starts before P0 runs once end to end. The thin P0 gate is the night of 4 Nov, fallback midday 5 Nov, with a fixed cut order that never touches the six safety tests, the evidence checker or the report.

## 2. Steps for my area, from docs/12 section 3

The area slot in the session rules was left unfilled, so both areas are planned below. Only the area the builder names will be worked. Tests marked first are written before the code that passes them, per the session rules.

### Backend steps, Phases 1 to 5 and 7

| Step | Files to create | Tests first | Success criterion, exact from docs/12 | Docs it depends on |
|---|---|---|---|---|
| 1.1 Skeleton, backend part | backend/app/main.py with a health route, empty feature folders under backend/app/features, backend/app/shared | a test that the health route answers | Backend starts and answers health. Committed | 03 |
| 2.1 Database and shared | backend/app/shared for config, database connection, id and hash helpers, clock, the error format,.SQL schema creation | tests for id and hash helpers and schema creation | Tables created. Helpers tested | 02 s5, 06 s7 |
| 2.2 audit | backend/app/features/audit, api.py, service.py, schemas.py, router.py, its tests folder | the chain test: append two entries, edit one, verify fails, plus a clean verify passes test | Test 5 passes: editing one entry fails verify | 07 s3, 07 s4 |
| 2.3 scope | backend/app/features/scope, same file set | the first three safety tests: target outside the CIDR denied, hostname resolving outside scope denied, excluded host inside an allowed range denied | Tests 1 to 3 pass | 07 |
| 2.4 gateway | backend/app/features/gateway, profile classification table, ActionGate service, TaintMarker | safety tests 4 and 6, plus a test that each gate decision writes an audit entry | Tests 4 and 6 pass. Decisions write audit entries | 05 s2, 07 |
| 2.5 approvals | backend/app/features/approvals, queue service, human only router mounted separately, token check | a test that a held action never runs without approval, and a test that an approval fails if the action arguments change | Held action never runs without approval. Approval fails if arguments change | 06 s5 |
| 3.1 runs skeleton | backend/app/features/runs, run lifecycle, adapter interface, status model, WebSocket event skeleton | a fake adapter test that runs and reports status | A fake adapter can run and report status | 05 s1, 06 s6 |
| 3.2 adapters/nmap | backend/app/features/adapters/nmap, profiles.py, parser.py, runner | a parser test written against the captured fixture first, before any live run | Parser passes on the captured fixture. A live run produces a raw file, sha256 and findings | 05 s3 |
| 3.3 adapters/zap | backend/app/features/adapters/zap, same file set | parser test against a real alerts fixture | Baseline run works live. Active profile reaches HOLD | 05 s4 |
| 3.4 adapters/nikto | backend/app/features/adapters/nikto, same file set | parser test against a real output file, plus the failure path test | Parser handles a real output. Failure path recorded cleanly | 05 s5 |
| 4.1 findings | backend/app/features/findings, schema, storage, validation | validation rule test, a parsed alert becomes a stored finding | A parsed alert becomes a valid stored finding | 06 s1, 06 s2 |
| 4.2 evidence | backend/app/features/evidence, store and checker | tests for excerpt rule, integrity rule, CVE rule, asset rule | A finding with a fake excerpt or CVE is rejected with a reason | 04 s3 |
| 4.3 dedupe | backend/app/features/findings, dedupe module | merge test and distinct asset test | Two tools reporting one issue merge. Different assets stay separate | 06 s3 |
| 4.4 risk | backend/app/features/risk, ranking service | determinism test, same inputs give the same score | Same inputs always give the same score | 02 s7 |
| 5.1 llm | backend/app/features/llm, router, cache, budget, record and replay, redaction | tests for LIVE then REPLAY off the recording, and a loud failure on a REPLAY cache miss | A call works LIVE. The same call works from REPLAY. A cache miss in REPLAY fails loudly | 04 s5, 04 s7 |
| 5.2 planner | backend/app/features/planner, proposal model, validation, prompt, loop limits | invalid JSON retry once then fail, repeated action hash rejected | Invalid JSON retries once then fails the step. Repeated action hash is rejected | 04 s2, 04 s9, 02 s6 |
| 5.3 runs loop | backend/app/features/runs, RunState builder, orchestration, stop reasons | a scripted loop test ending in a stop reason | One request produces a plan, runs allowed steps, holds the active one, stops with a reason | 02 s2, 02 s4 |
| 7.1 reports | backend/app/features/reports, templates, PDF rendering | section presence test on rendered PDF content | A PDF downloads with all six sections and evidence references | 08 |

Shared lab steps 1.2 and 1.3 (compose file, fixture capture, version recording) are not covered per area here because they are shared groundwork; whichever area the builder assigns takes them, or they stay with the builder hand driven, since the docs require capturing real output and reading licences, which the builder should verify.

### Frontend steps, Phase 6, thin first

| Step | Files to create | Tests first | Success criterion, exact from docs/12 | Docs it depends on |
|---|---|---|---|---|
| 6.1 shared and app | frontend/src/app route files for five pages, layout.tsx, providers.tsx, shared/api/client.ts, shared/ws useRunEvents hook, shared/ui components from docs/13, shared/styles tokens.css and base.css | a test for the API client error parsing and one for the ws hook state handling, which is the minimum docs/14 s7 calls for | Navigation works across five empty screens | 13, 14 |
| 6.2 scope-chat and plan-run | frontend/src/features/scope-chat, plan-run modules plus thin route files | the minimum tests docs/14 s7 allows: the API client error parsing and the ws hook state handling | Out of scope target shows DENY. Plan updates live | 09 s2.1, 09 s2.2 |
| 6.3 findings | frontend/src/features/findings, table, drawer, chart, api, types, hook | as above, shared layer minimum | Evidence drawer shows excerpt, raw reference, sha256 | 09 s2.3 |
| 6.4 approvals and report-audit | frontend/src/features/approvals and report-audit | as above | Held action can be approved only here. Verify shows a result | 09 s2.4, 09 s2.5 |

Frontend only extras from the session rules: load the named design skills and use them only for craft inside the doc tokens, after a screen works with real data, capped at 60 minutes of polish per day until the thin gate passes. Skill research (source repo, exact install command, licence) goes to the builder to run, one command at a time, and gets recorded in docs/03 and the README acknowledgements.

## 3. Inconsistencies, gaps, ambiguities and risks found across the docs

Listed, not fixed. None were silently corrected.

1. The area slot in the session rules placeholder was never filled, so BACKEND, FRONTEND or BOTH is unknown. This blocks knowing which steps are mine and how to coordinate with the other agent.
2. Docs/07 s3 rule 5 says every tool run is an AuditChain entry, and docs/12 s2 rule 2 says adapters depend on shared only, while audit also depends only on shared. Somebody must write the tool run audit entry. If the adapter calls audit directly, this breaks the one way dependence rule. The runs orchestrator should probably write it, since runs is the only coordinator, but no document says so explicitly.
3. The docs/06 endpoint list has no route that returns the chat agent reply for the scope-chat screen. docs/09 s2.1 promises the agent replies with its understanding and the scope check result, but there is no chat message table, no chat endpoint and no AI call defined for that reply. It is unclear whether the chat reply comes from the planner role, a separate role with a separate llm category, or whether the scope check summary stands in for it.
4. The action hash definition, hash of tool, normalized target and normalized arguments, says the arguments are normalized but no document defines the normalization. Profile mapping makes flags deterministic, so this may reduce to tool, target and profile, but that is my reading, not the doc.
5. ZAP confirmed status depends on the tool reporting its highest confidence level (docs/04 s3 DECISION), and ZAP confidence values are UNVERIFIED. If ZAP uses numeric confidence values, the mapping from value to confirmed is undefined.
6. Open item: docs/05 s2 flags that Nikto may be intrusive and reclassifies niktoDefault as active, meaning HOLD, if the organizers say so. Until answered, the classification table is provisional.
7. The audit chain head being displayed and signed is discussed in docs/02 s12 (only a chain head signing change would detect a full rewrite), yet the verify endpoint response (docs/06 s4) returns only valid flag and first broken sequence, no head value. Showing the head on screen as a residual risk control has no endpoint backing it.
8. docs/13 s1 suggests copying this file to the repo root as DESIGN.md if a tool looks for that name, but the file is in docs and named with a numeric prefix. The copy step is a tooling action and must not drift from the source.
9. docs/12 s1 moves AuditChain from the master context schedule (night of 4 Nov) to the evening of 2 Nov, justified because the gateway writes to it from its first decision. This is a deliberate deviation from the master context, not from the docs, but it is a decision to confirm.
10. docs/06 s4 lists PATCH /api/findings/{findingId} for analyst override of severity or status, and docs/05 or docs/08 say overrides are logged and shown in report limitations. The report limitations section (docs/08 s2, section 6) lists analyst overrides as part of the source data. That path from override to the PDF sections is clear, but the override response shows only updated finding and audit entry id, no override record id, so report section 6 has to search the audit trail, which has search by runId only.
11. docs/12 s2 rule 1 says other features may import a feature only through that feature's api.py, and the run loop must run adapters through their api.py while also receiving parsed findings through evidence or findings api. The exact call path from runs to a parsed finding, whether the adapter directly hands parsed findings to evidence or whether runs coordinates that handoff, is ambiguous.
12. Gateway classification covers profile and tool, but the planner proposal has optional parameters (ports, path). No doc says whether gate validation also bounds those parameter values, for example whether a ports string could hide flags in it. This looks like a gap in the gate spec.
13. Event timeline risk, not a doc bug: from 2 Nov 2 PM IST onward is the only build time, 45 estimated hours against around 34 usable hours to the thin gate. The cut order in docs/12 s1 is the mitigation.

## 4. Day one UNVERIFIED items that need real verification

From the verified list in docs/03 s5 and each doc's UNVERIFIED labels:

1. All installed versions: Python, Node, Next.js, Docker, Nmap, Nikto, ZAP, Juice Shop and DVWA image tags, and every Python and JS package. Record in docs/03.
2. Free tier limits for Gemini, the second model family, and OpenRouter, read from the real consoles.
3. Real fixtures: one Nmap XML per profile, one ZAP alerts JSON from a baseline and an active scan, one Nikto output valid or not, all against the local lab.
4. ZAP API calls and alert confidence values, checked against the running daemon.
5. Nikto JSON validity on the real run.
6. Whether WeasyPrint renders a PDF inside the backend container, needing system libraries.
7. Next.js installed version behavior for page params and client directive boundaries.
8. Licence files for Nmap, ZAP, Nikto, DVWA, Juice Shop, defusedxml, the cvss package, Jinja2, WeasyPrint, httpx, FastAPI, pydantic, uvicorn and the frontend dependencies, read before the README states them.
9. Laptop OS and RAM for lab sizing.
10. Clean clone run, which docs/07 s8 marks as the compliance test for demo readiness.
11. Skill install: which skill the builder has in mind beyond Impeccable and UI UX Pro Max, its source repo, exact install command, and its licence.

## 5. Questions for the builder

1. Which area is this session, BACKEND, FRONTEND or BOTH. The placeholder in the session rules was left blank.
2. What is the current IST date and time. Required by Stage 2 before any code, scaffolding, docker, install or dependency change, and I will not guess.
3. Which model keys are ready, Gemini plus Grok or Gemini plus Groq, and has the second family been decided.
4. Have the organizer answers arrived on prior code, external LLM use, lab release timing, live evaluation, and whether Nikto counts as an active scan.
5. Which design skill is being added besides Impeccable and UI UX Pro Max, and is the repo going to be searched for the name conflict noted in the README open items before more content is created.

Waiting for the builder to say go after the area and time gates are answered.
