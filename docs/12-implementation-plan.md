# Warrant Implementation Plan

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Label key: VERIFIED, UNVERIFIED, DECISION.

Implementation status: nothing is built. Every duration below is a DECISION estimate for generating code with an AI coding tool, reading it, and testing it. None of them has been measured.

Build philosophy. Documents first. Build the thinnest working path through every feature, then deepen. Test after every step. Commit after every step, never squash. One terminal command at a time while setting up. Read every file the tool generates, because you must explain it.

---

## 1. Time budget and the honest problem

Event runs 2 Nov 2:00 PM to 7 Nov 11:59 PM IST. Submission window opens 4 Nov 12:00 AM. VERIFIED from the event facts.

The master context schedule has a P0 gate on the night of 4 Nov. Adding up the step durations in Phases 1 to 7 gives 45 hours of work (4, 8, 8, 6, 8, 7.5 and 3.5 hours). From the start to the end of 4 Nov is 58 elapsed hours. Assuming two nights of 8 hours sleep and about 8 hours of meals and breaks, about 34 hours remain. To midday 5 Nov it is 70 elapsed hours and about 40 usable. These are arithmetic on draft estimates and a sleep assumption, so treat them as a warning, not a measurement.

DECISION. Two consequences:

1. The gate becomes a thin gate. By the end of 4 Nov, P0 must run end to end once in its thinnest form: one target, one Nmap run, findings in a list, an audit entry, and a minimal PDF. The planner may run in REPLAY at that point. Depth comes after.
2. Hard fallback gate: midday 5 Nov. If the thin slice is not working by then, cut in this order: frontend polish, Nikto live (keep the adapter, show the failure path), the severity chart, the integration matrix screen. Never cut the six safety tests, the evidence checker or the report.

The master context schedule does not list the planner, the model router or the frontend. This plan adds them in Phases 5 and 6.

The master schedule builds the audit chain on 4 Nov. This plan moves it to the evening of 2 Nov, because the gateway writes to it from its first decision.

| Day | Work | Phases |
|---|---|---|
| 1 Nov | Git, docs commit, no code | 0 |
| 2 Nov, from 2 PM | Skeleton, lab, fixtures, audit, scope, gateway | 1 and 2 |
| 3 Nov | Approvals, adapters, findings pipeline start | 2 to 4 |
| 4 Nov | Findings pipeline, router, planner, run loop, thin frontend, minimal report. Thin gate by night | 4 to 7 |
| 5 Nov | Fallback gate by midday. Deepen P0. Then P1 in order | 7, 8 |
| 6 Nov | PDF and UI polish, evaluation numbers, record the video | 9 |
| 7 Nov | Submission pack, matrix update, PPT, submit by evening | 9 |

## 2. Project structure, organised by feature

DECISION. Folders group code by what it does for the analyst, not by file type. Each feature owns everything it needs: its routes, logic, data shapes, parsers and tests. This replaces the controllers, services, routes split used in earlier projects.

```
warrant-vapt-agent/
  README.md
  docs/                         the fifteen project documents and an index
  lab/                          docker compose, lab config
  fixtures/                     captured tool output, kept out of git if confidential
  scripts/                      small helper scripts, only if needed
  backend/
    app/
      main.py                   creates the app and mounts feature routers
      shared/                   config, database connection, ids, hashing, clock, error format
      features/
        scope/                  ScopeRegistry, CIDR and DNS checks
        gateway/                ActionGate, action classes, TaintMarker
        approvals/              ApprovalQueue, human only router and token
        audit/                  AuditChain, verify
        planner/                planner prompt, proposal validation, loop limits
        llm/                    model router, cache, budget, record and replay, redaction
        runs/                   run lifecycle, RunState builder, orchestration, WebSocket events
        adapters/
          nmap/
          zap/
          nikto/
          imports/              P1 importers
        findings/               schema, storage, dedupe
        evidence/               evidence store, checker
        risk/                   deterministic ranking
        reports/                templates, PDF rendering
        integrations/           integration matrix endpoint
        debate/                 P1 thesis, antithesis, final
  frontend/
    src/
      app/                      Next.js routes only. Each page file renders a feature page
      shared/                   api client, WebSocket client, small UI primitives
      features/
        scope-chat/
        plan-run/
        findings/
        approvals/
        report-audit/
```

Inside a backend feature, files are flat until the feature outgrows them:

```
features/<name>/
  api.py          the only file other features may import
  router.py       HTTP routes, if the feature has any
  service.py      the logic
  schemas.py      pydantic models
  tests/          tests for this feature
```

Adapter folders also hold profiles.py (the fixed command or API mapping) and parser.py.

Rules, all DECISION:

1. A feature imports another feature only through that feature's api.py. No reaching into internals.
2. Dependencies point one way, no cycles. Allowed directions: audit depends on shared. scope depends on audit. approvals depends on audit. gateway depends on scope, approvals and audit. adapters depend on shared only. findings depends on shared. evidence depends on findings. risk depends on findings. planner depends on llm. runs is the only orchestrator and depends on gateway, approvals, adapters, planner, evidence, findings, risk and debate. approvals never calls runs. runs reads the decision through approvals.api and resumes the held action itself, which avoids a cycle. reports reads from findings, evidence, audit and runs. debate depends on llm and evidence.
3. Nothing enters shared until two features need it.
4. Each feature has its own tests folder. A test for a feature never imports another feature's internals.
5. Keep files under about 200 lines. Split by responsibility, not by type.
6. Planner never supplies command flags. Adapters map profile names to fixed commands.
7. Scaling rule. A new tool is a new folder under adapters. A new screen is a new folder under frontend features. Nothing else should need editing except the router mount and the profile table.

## 3. Phases and steps

Format per step: duration (DECISION), goal and tasks, success criteria, reference documents.

### Phase 0. Tonight, 1 Nov

| Step | Duration | Goal and tasks | Success criteria | Reference |
|---|---|---|---|---|
| 0.1 Git and docs | 30 min | Create the local folder, initialise git, add `docs/` and a stub README, commit as one planning commit, push. Write no code | Remote shows docs only. History starts with the planning commit | 11 |

### Phase 1. Foundation and lab, 2 Nov from 2 PM

| Step | Duration | Goal and tasks | Success criteria | Reference |
|---|---|---|---|---|
| 1.1 Skeleton | 45 min | Create the folder tree with empty feature folders, a backend entry that serves a health route, and a minimal Next.js app. Record installed versions | Backend starts and answers health. Frontend loads. Committed | 03 |
| 1.2 Lab | 90 min | Compose file for zap, Juice Shop, DVWA, isolated network, ports on localhost | Targets open on localhost. ZAP daemon answers with its API key | 03 section 3 |
| 1.3 Verify and capture | 90 min | Run the day one list, capture fixtures, read the free tier limits, read licences, record versions in the Tech Stack document | Fixtures saved. Versions and limits written down. Open questions answered or logged | 03 section 5, 05 section 8 |
| 1.4 Organizer check | 15 min | Read Discord for the lab release and answers. Update docs if the lab, LLM or prior code answers arrived | Answers recorded in PRD open questions | 01 |

### Phase 2. Safety core, 2 Nov evening to 3 Nov

Write each test first, then the code that passes it.

| Step | Duration | Goal and tasks | Success criteria | Reference |
|---|---|---|---|---|
| 2.1 Database and shared | 60 min | SQLite connection, tables from the Architecture state list, id and hash helpers, error format | Tables created. Helpers tested | 02 section 5, 06 section 7 |
| 2.2 audit | 90 min | Append only chain, verify function, record entry | Test 5 passes: editing one entry fails verify | 07 sections 3 and 4 |
| 2.3 scope | 120 min | Registry, real CIDR math, DNS resolve and recheck, exclusions beat inclusions | Tests 1 to 3 pass | 07 |
| 2.4 gateway | 120 min | Profile classification table, ALLOW, DENY, HOLD, TaintMarker | Tests 4 and 6 pass. Decisions write audit entries | 05 section 2, 07 |
| 2.5 approvals | 90 min | Queue, human only router and token, approval covers one action hash | Held action never runs without approval. Approval fails if arguments change | 06 section 5 |

### Phase 3. Adapters, 3 Nov

| Step | Duration | Goal and tasks | Success criteria | Reference |
|---|---|---|---|---|
| 3.1 runs skeleton | 60 min | Run lifecycle, adapter interface, status model, WebSocket events skeleton | A fake adapter can run and report status | 05 section 1, 06 section 6 |
| 3.2 adapters/nmap | 120 min | Profiles, subprocess with timeout, XML parser with defusedxml | Parser passes on the captured fixture. A live run produces a raw file, sha256 and findings | 05 section 3 |
| 3.3 adapters/zap | 180 min | Baseline and active profiles, API calls with key, polling, alert parser | Baseline run works live. Active profile reaches HOLD | 05 section 4 |
| 3.4 adapters/nikto | 120 min | Profile, JSON parse, fallback format | Parser handles a real output. Failure path recorded cleanly | 05 section 5 |

### Phase 4. Findings pipeline, 3 Nov night to 4 Nov

| Step | Duration | Goal and tasks | Success criteria | Reference |
|---|---|---|---|---|
| 4.1 findings | 90 min | Schema, storage, validation rules | A parsed alert becomes a valid stored finding | 06 sections 1 and 2 |
| 4.2 evidence | 120 min | Evidence store, checker rules 1 to 8 | A finding with a fake excerpt or CVE is rejected with a reason | 04 section 3 |
| 4.3 dedupe | 90 min | Dedupe key, merge, keep sources and evidence, keep distinct assets | Two tools reporting one issue merge. Different assets stay separate | 06 section 3 |
| 4.4 risk | 60 min | Ranking formula with visible inputs | Same inputs always give the same score | 02 section 7 |

### Phase 5. Planner and model router, 4 Nov

| Step | Duration | Goal and tasks | Success criteria | Reference |
|---|---|---|---|---|
| 5.1 llm | 180 min | Router, fallback lists, cache, budget, backoff, record and replay, redaction, LIVE or REPLAY labels | A call works LIVE. The same call works from REPLAY. A cache miss in REPLAY fails loudly | 04 sections 5 and 7 |
| 5.2 planner | 180 min | Proposal model and validation, prompt draft, loop limits | Invalid JSON retries once then fails the step. Repeated action hash is rejected | 04 sections 2 and 9, 02 section 6 |
| 5.3 runs loop | 120 min | RunState builder, propose, gate, run, parse, check, update, stop reasons, events | One request produces a plan, runs allowed steps, holds the active one, stops with a reason | 02 sections 2 and 4 |

### Phase 6. Frontend, 4 Nov, thin first

| Step | Duration | Goal and tasks | Success criteria | Reference |
|---|---|---|---|---|
| 6.1 shared and app | 60 min | Next.js route files, api client, WebSocket hook, UI primitives from design.md | Navigation works across five empty screens | 13, 14 |
| 6.2 `scope-chat` and `plan-run` | 150 min | Scope form, scope result, plan list, live status, mode badges | Out of scope target shows DENY. Plan updates live | 09 sections 2.1 and 2.2 |
| 6.3 findings | 120 min | Table, evidence drawer, status and origin badges | Evidence drawer shows excerpt, raw reference, sha256 | 09 section 2.3 |
| 6.4 `approvals` and `report-audit` | 120 min | Approve and reject with reason, audit viewer with verify, report download | Held action can be approved only here. Verify shows a result | 09 sections 2.4 and 2.5 |

### Phase 7. Report and thin gate, 4 Nov night

| Step | Duration | Goal and tasks | Success criteria | Reference |
|---|---|---|---|---|
| 7.1 reports | 150 min | Jinja2 templates, six sections, PDF via WeasyPrint | A PDF downloads with all six sections and evidence references | 08 |
| 7.2 Thin gate | 60 min | One run from the UI to a downloaded PDF on a practice target | Gate passed, or the fallback gate is declared and cuts applied | this document, section 1 |

### Phase 8. P1, in this order, only after the gate

| Step | Duration | Goal | Success criteria | Reference |
|---|---|---|---|---|
| 8.1 Injection A and B | 180 min | Planted hostile text, unprotected versus protected run | Honest result recorded, labelled LIVE or REPLAY | 10 section 3 |
| 8.2 debate | 240 min | Thesis, antithesis, final, one round, severity threshold | A refutation is shown only if it really happened | 04 section 4 |
| 8.3 Adaptive replanning | 180 min | Planner uses RunState memory to choose follow up scans | Different services lead to different next steps | 02 section 5 |
| 8.4 adapters/imports | 180 min | Greenbone, Nessus, Burp importers | Each parses a public sample. Labelled IMPORT | 05 section 6 |
| 8.5 NVD lookup | 120 min | Validate and enrich CVE ids with caching | Lookup failure leaves tool data intact | 05 section 7 |

### Phase 9. Evaluation, polish, submission

| Step | Duration | Goal and tasks | Success criteria | Reference |
|---|---|---|---|---|
| 9.1 Evaluation | 180 min | Define the detectable subset first, run, adjudicate a sample, record numbers | Precision, recall and caveats written down, measured only | 10 sections 1 and 2 |
| 9.2 Polish | 240 min | Failure paths, empty states, report layout, UI details | Every failure in 02 section 9 shows a clean message | 02, 09 |
| 9.3 Rehearse and record | 180 min | Two full runs on a clean clone, record the video | Video within target length, LIVE and REPLAY stated | 10 sections 4 to 8 |
| 9.4 Submit | 120 min | README, PPT, matrix update last, link tests, submit by evening 7 Nov | Checklist in 11 section 8 is all done | 11 |

## 4. Milestones

| Milestone | Target | Deliverables |
|---|---|---|
| 1. Foundation | Evening 2 Nov | Skeleton, lab up, fixtures, versions recorded |
| 2. Safety core | Morning 3 Nov | Six tests pass |
| 3. Adapters | Night 3 Nov | Nmap, ZAP, Nikto produce raw output and parsed findings |
| 4. Thin P0 | Night 4 Nov, fallback midday 5 Nov | One run from UI to PDF |
| 5. P1 | 5 to 6 Nov | In listed order, as time allows |
| 6. Submission | Evening 7 Nov | All three mandatory items submitted |

## 5. AI coding session blocks

Paste the relevant block at the top of every Jules or Antigravity session. Add the feature spec and the relevant document sections after it.

Backend block:

```
WARRANT BACKEND SESSION RULES
Python with FastAPI and pydantic. Versions are those recorded in docs/03-tech-stack.md.
Code is organised by feature under backend/app/features. Each feature owns api.py, router.py, service.py, schemas.py and tests.
Other features may import a feature only through its api.py. Dependencies point one way. See docs/12-implementation-plan.md section 2.
Nothing goes in shared until two features need it.
Do not add dependencies that are not in docs/03-tech-stack.md.
Planner output never contains raw command flags. Adapters map profile names to fixed commands.
Parse all XML with defusedxml. Never put secrets in code, logs or prompts.
API JSON uses camelCase. Errors use the format in docs/06-finding-schema-and-api.md.
Never invent tool output, CVE ids, versions or scores in code, tests or docs.
Keep files under about 200 lines. Ask before changing any decision recorded in docs.
```

Frontend block: see docs/14-frontend-guidelines.md, section 9, and docs/13-design.md, section 9.

## 6. Risks

See the PRD risk table. Additional planning risks:

| Risk | Mitigation |
|---|---|
| P0 estimates exceed available hours | Thin gate rule and cut order in section 1 |
| Feature folder rules erode under time pressure | Check the dependency directions at the end of each phase |
| Generated code the builder cannot explain | One hour of reading per day, using the simple guide |
| Adapter surprises on real output | Capture fixtures first and write parsers against them |

## 7. Success criteria for the build

1. All P0 items from the PRD scope lock work once end to end against the lab.
2. The six safety tests pass.
3. The report contains the six required sections and traceable evidence.
4. The integration matrix matches what is demonstrated.
5. Every file can be explained by the builder.

## 8. Not implemented

Everything. This is a plan.
