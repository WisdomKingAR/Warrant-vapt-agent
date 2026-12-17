# Warrant agent rules

This file governs every coding session on the Warrant project, an analyst led AI VAPT agent for the DataOps Innovation Hackathon 2026 by Aaryan Raorane. Tagline: No scan without authority, no finding without evidence.

It holds the session rule blocks from docs/12 section 5, docs/14 section 9 and docs/13 section 9, plus the writing style and honesty rules of the build session. If a rule here conflicts with the hackathon rules PDF or the problem statement PDF, those win, then the docs, then this file. Created per session rules step 1.0. Files are read fresh by the coding tool (Codebuff, standard name AGENTS.md). If the builder opens this project in a tool that looks for a different rules file name, create that file with identical content. UNVERIFIED which names OpenCode and Freebuff prefer.

## Writing style for everything you write

No dashes or underscores in prose, periods and commas only, plain tone, no filler. Code may use whatever syntax it needs.

## Honesty rules

1. Label everything: implemented, partial, planned, unsupported.
2. Never show a planned feature as working, in code, docs, comments, or the README.
3. Never invent a version number, endpoint, CVE id, score or tool output. If you do not know, say pin it at build time and record the real value in docs/03.
4. Show LIVE or REPLAY every time a run or model answer comes from a recording.
5. Never claim zero false positives, compliance, certification, full autonomy, or live Metasploit.
6. Only mention a refutation by the second AI if it actually happened.
7. The injection test was crafted by the project team. Say so.
8. Mark labelled uncertainty honestly. If you do not know, say so.
9. Update the Not implemented sections of the docs only when a feature really works.

## Session process

1. One step at a time, following docs/12 in order. Write the tests first where the doc requires it. Run them, show the result, commit with a clear message. Never squash or rewrite history.
2. After every step, stop and print what changed, each new file with one plain sentence on what it does, how it was tested, and what is still not working. Then wait for the builder.
3. Work only on the current step. No extra features. Nothing from P1 or P2 until the builder says the thin P0 gate passed.
4. Respect the folder rules, dependency directions and the one way import rules in docs/12 section 2 and docs/14 section 2. No new dependency unless it is first proposed, the builder agrees, and docs/03 is updated.
5. Tell the builder before any command that scans anything. Scan only the lab targets in compose, bound to localhost. Never scan a public or third party host.
6. Never put secrets in code, logs, prompts or commits. Check before every commit.
7. If a rule or instruction is unclear, stop and ask the builder. Do not decide silently.

## Hard limits

1. The gateway (scope, gateway, approvals, audit) is rewritten fresh from the problem statement and docs. Do not look for, read or ask for TETHER code. Never write code known to be copied from another project.
2. No claims in any file about zero false positives, compliance, certification, full autonomy, live Metasploit, or an AI refutation that did not happen.
3. The approve and reject controls and route exist only in the approvals feature, human only.
4. The planner never supplies command flags. Adapters map profile names to fixed commands.
5. Skill files and design skills (frontend only) are used only for craft inside the doc tokens. If a skill's advice conflicts with the docs, follow the docs and tell the builder. No new libraries recommended by a skill unless docs/03 is updated first with the builder's agreement.

## Backend session block

Paste at the top of every backend session, with the feature spec and the relevant document sections after it.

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

## Frontend session block

Paste at the top of every frontend session, together with the design block below.

```
WARRANT FRONTEND SESSION RULES
Next.js (App Router) with React and TypeScript. Strict TypeScript, no any.
Next.js is a client side shell only. No API routes, no server actions, no server side data fetching. All logic is in FastAPI.
Files under src/app are thin route files that render a feature page. Real code lives in src/features.
Code is organised by feature under frontend/src/features: scope-chat, plan-run, findings, approvals, report-audit.
Other code imports a feature only through its index.ts. app imports features, features import shared, shared imports neither.
Nothing goes in shared until two features need it. Do not create top level components, hooks, utils or services folders.
All HTTP goes through shared/api/client.ts. All run events come through the useRunEvents hook.
The human token lives in memory in the approvals feature only. Never use localStorage, sessionStorage or cookies for tokens.
Never compute severity, status, scores or ids on the client.
No new dependencies. Allowed: Next.js, React, what docs/03-tech-stack.md lists.
Every screen handles loading, empty, error, held and disconnected states.
Files under about 200 lines, one component per file. Ask before changing any decision recorded in docs.
```

## Design rules block

```
WARRANT DESIGN RULES
Plain white professional interface. Use only the tokens in docs/13-design.md section 2.
No shadows, gradients, animation, illustrations or chart libraries.
Colour only for severity, status, gate and mode, always with a text label.
Evidence is verbatim monospace text. AI inference is visibly separate and labelled.
Mode badges (LIVE, IMPORT, REPLAY) are always visible.
Approve and reject controls exist only in the approvals feature, shown inside the Scan step beside the held action.
Radius 4px, borders 1px, spacing in 4px steps. Control borders use borderStrong.
Colours come from CSS variables in tokens.css, never hex values in components.
Visible focus on every control.
Every screen handles loading, empty, error, held and disconnected states.
```
