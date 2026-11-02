# Warrant Frontend Guidelines

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Label key: VERIFIED, UNVERIFIED, DECISION.

Implementation status: nothing is built. Visual rules are in docs/13-design.md. Screen behavior is in docs/09-ui-spec.md. API shapes are in docs/06-finding-schema-and-api.md. This file covers how the frontend code is organised and written.

---

## 1. Stack

DECISION. Next.js (App Router) with React and TypeScript, as in docs/03-tech-stack.md. Versions VERIFY AT BUILD. Next.js file based routing replaces a router library, so there are no additions beyond the Tech Stack document.

Next.js is used as a client side shell only. All logic lives in the FastAPI backend. Do not use Next.js API routes, server actions or server side data fetching. Pages and feature components that use state, effects or the WebSocket hook are client components and carry the use client directive. Check the installed Next.js version's docs for how page params work, because older generated code can break on newer versions.

Deliberately not used: state management library, UI kit, chart library, CSS framework, form library. Plain React state and context, plain CSS with variables from design.md, a hand drawn SVG bar chart, native fetch. Fewer libraries means fewer things to explain.

## 2. Folder layout, by feature

```
frontend/src/
  app/                      Next.js routes only. Page files stay thin and render a feature page
    layout.tsx              top bar and providers
    providers.tsx           context providers
    scope/page.tsx
    run/page.tsx
    findings/page.tsx
    approvals/page.tsx
    report/page.tsx
  shared/
    api/                    client.ts, error handling, request ids
    ws/                     useRunEvents hook
    ui/                     Button, Input, Table, Badge, Drawer, Banner, CodeBlock, EmptyState
    styles/                 tokens.css, base.css
  features/
    scope-chat/
    plan-run/
    findings/
    approvals/
    report-audit/
```

Inside a feature, keep files flat until it has more than about eight files:

```
features/findings/
  index.ts                  the only file other code may import from
  FindingsPage.tsx
  FindingsTable.tsx
  EvidenceDrawer.tsx
  SeverityChart.tsx
  api.ts                    calls for this feature
  types.ts                  types for this feature
  useFindings.ts
```

## 3. Rules

1. A feature imports from another feature only through its index.ts. No reaching into internals.
2. app imports features. Features import shared. shared imports nothing from features or app.
3. Nothing enters shared until two features use it. Start in the feature, move later.
4. One component per file. Files under about 200 lines.
5. Names. Components in PascalCase files, hooks start with use, everything else camelCase. API field names are camelCase and are used as they come from the backend. No renaming layers.
6. Types for API data live in the feature's types.ts and mirror docs/06. Keep them in sync by hand and note the document section in a comment.
7. No any. Strict TypeScript on.
8. No new dependency without adding it to docs/03-tech-stack.md.

## 4. Talking to the backend

1. All HTTP goes through shared/api/client.ts. It parses the error format and attaches the request id to thrown errors. There is no login, so it sends no auth header.
2. The human token is used only by the approvals feature, for the human route. It is held in memory in a context, never in localStorage, sessionStorage or a cookie. A page refresh asks for it again. DECISION.
3. WebSocket: one hook, useRunEvents(runId), in shared/ws. It reconnects with a short backoff, exposes connection state, and delivers typed events from docs/06 section 6. Features subscribe through the hook only.
4. Data loading: each feature has its own hook that loads on mount and refreshes on relevant events. Every hook returns data, loading, error and an empty flag.
5. Never compute scores, severity, status or ids on the client. Display what the backend sends.

## 5. State

1. Local component state first.
2. Run level state (current run, connection state, mode) lives in one context in app/providers.tsx.
3. Server data is not copied into global state. Re fetch or update from events.
4. Form state is local to the form.

## 6. Every screen handles five states

Loading, empty, error, held, disconnected. Use the shared Banner and EmptyState. A screen without all five is not done. States are defined in docs/09-ui-spec.md section 3.

## 7. Accessibility and quality

1. Follow docs/13-design.md section 7.
2. Use real buttons, links, table headers and labels, not clickable divs.
3. The evidence drawer traps focus and returns it to the row that opened it.
4. No console errors on a normal run. Check before each demo rehearsal.
5. One test per feature for its main logic, if time allows. At minimum, test the API client error parsing and the ws hook state handling.

## 8. Do and do not for generated code

Do:

1. Build the thin version of a screen first, then deepen.
2. Keep each feature's code inside its folder.
3. Add a one line comment at the top of index.ts saying what the feature is for.
4. Read every generated file before committing.

Do not:

1. Create top level folders named components, hooks, utils, services or types.
2. Put API calls inside components. Use the feature's api.ts and hook.
3. Store tokens in browser storage.
4. Add approve or reject controls outside the approvals feature.
5. Show a value the backend did not send, or treat a model suggestion as fact.

## 9. Frontend session block

Paste at the top of every frontend coding session, together with the block in docs/13-design.md section 9.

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

## 10. Not implemented

No frontend code exists yet. The frontend stack now matches docs/03-tech-stack.md, with no extra dependencies.
