# Warrant Finding Schema and API Contract

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Label key: VERIFIED, UNVERIFIED, DECISION. All shapes are DECISION drafts until the first end to end run.

Implementation status: nothing is implemented.

---

## 1. Finding schema

```json
{
  "findingId": "F-0001",
  "title": "string",
  "description": "string",
  "asset": { "host": "10.0.0.5", "port": 3000, "protocol": "tcp", "url": "optional", "parameter": "optional" },
  "sources": [
    { "tool": "zap", "ruleId": "string", "runId": "string", "toolSeverity": "string", "mode": "LIVE | IMPORT | REPLAY" }
  ],
  "cwe": ["CWE-79"],
  "cve": [ { "id": "CVE-XXXX-YYYY", "origin": "rawToolOutput | nvd" } ],
  "cvss": { "score": null, "vector": null, "origin": "tool | nvd | aiEstimated | none" },
  "severity": "info | low | medium | high | critical",
  "riskFactors": { "exposure": "string", "exploitability": "string", "assetImpact": "string", "confidence": 0.0 },
  "priorityScore": 0.0,
  "status": "suspected | confirmed | rejected",
  "rejectionReason": "string or null",
  "validation": { "requiresApproval": false, "approvalId": null, "outcome": null },
  "evidence": [
    { "evidenceId": "E-0001", "tool": "zap", "runId": "string", "rawRef": "file and offset", "excerpt": "string", "capturedAt": "ISO time", "sha256": "string" }
  ],
  "observation": "what the tool output directly shows",
  "aiInference": { "text": "what a model concluded", "model": "string", "labelledAs": "inference" },
  "standards": { "owasp": "string", "attack": "string", "csf": "string", "heuristic": true },
  "dedupeKey": "hash",
  "mergedFrom": ["F-0002"],
  "firstSeen": "ISO time",
  "lastSeen": "ISO time"
}
```

The placeholder values (host, CVE and CWE ids, ports) show shape only. They are not data.

## 2. Validation rules

1. findingId, title, asset.host, at least one source and at least one evidence record are required.
2. Every evidence record must pass the evidence checker rules in the Agent Spec before a finding can leave status rejected.
3. cve entries must have origin rawToolOutput or nvd, never a model.
4. cvss.origin aiEstimated is allowed only in P1 and the UI must label it AI estimated. cvss.origin none means score and vector are null.
5. severity is set from tool or NVD data. A model may not set it.
6. priorityScore is computed by the backend ranker only.
7. observation and aiInference are stored separately. aiInference.labelledAs is always inference.
8. standards.heuristic is always true, and the report carries the framework disclaimer.
9. A finding with status rejected keeps its record and reason but is excluded from the findings section of the report.
10. String fields are length capped. Draft caps: title 200, description 2000, excerpt 1000.
11. Timestamps are ISO 8601 in UTC and displayed in IST in the UI. DECISION.

## 3. Dedupe rule

DECISION, from problem statement 5.4.

1. Build dedupeKey from normalized title or rule id, CWE, asset and locator (path or port, plus parameter).
2. Findings with the same key across tools merge into one finding. The merged finding keeps every source and every evidence record, and mergedFrom lists the originals.
3. Findings on different assets are never merged, so distinct affected assets stay visible.
4. Same asset, same rule id, different locator are different findings.
5. Dedupe patterns from other tools (hashing title, CWE, host and path) are a pattern only. UNVERIFIED as a spec. Our key is our own.
6. Merge is logged in the AuditChain.

## 4. REST endpoints

Base path /api. JSON in and out. DECISION. There is no login in this build (docs/03-tech-stack.md section 2). CORS is limited to the local frontend origin. The only secret is the human token used by the approval route in section 5. The planner, router and adapters call backend functions directly and never use these HTTP routes.

| Method and path | Purpose | Request | Response |
|---|---|---|---|
| POST /api/scope | Register scope | targets, exclusions, assetImpact, allowedTools, rateLimits | scopeId, normalized scope |
| GET /api/scope/{scopeId} | Read scope | none | scope |
| POST /api/runs | Start a run from a chat request | scopeId, request text | runId, status |
| GET /api/runs/{runId} | Run summary | none | status, mode, stopReason, counts |
| GET /api/runs/{runId}/plan | Plan and rationale per step | none | list of proposals with gate decisions |
| GET /api/runs/{runId}/actions | Tool execution summary | none | actions with status, duration, errors |
| POST /api/runs/{runId}/stop | Analyst stop | none | status |
| GET /api/findings | List findings | query: runId, severity, status, tool | findings sorted by priority |
| GET /api/findings/{findingId} | One finding | none | finding |
| GET /api/evidence/{evidenceId} | Evidence with raw reference | none | excerpt, rawRef, sha256, source tool |
| POST /api/findings/{findingId}/explain | AI written explanation, changes nothing | none | explanation, fix, model, mode. 503 when no model answers |
| POST /api/assist/target | Suggest targets and tools from a sentence, registers nothing | sentence | targets, tools, model. 503 when no model answers |
| PATCH /api/findings/{findingId} | Analyst override of severity or status | field, value, reason | updated finding, audit entry id |
| GET /api/approvals | Held actions | query: status | approvals |
| GET /api/audit | Audit trail | query: runId, cursor | entries |
| GET /api/audit/verify | Verify the hash chain | none | valid flag, first broken sequence if any |
| POST /api/runs/{runId}/report | Generate the report | none | reportId |
| GET /api/reports/{reportId}/pdf | Download the PDF | none | application/pdf |
| GET /api/integrations | Integration matrix | none | per tool status, mode, notes |
| POST /api/imports | Upload an import file (P1) | multipart file, tool name, runId | importId, parsed counts |

Analyst overrides are logged with the reason and shown in the report limitations.

## 5. Human only approval route

DECISION. Held actions are decided through a route the agent code never calls.

| Method and path | Purpose | Request | Response |
|---|---|---|---|
| POST /api/human/approvals/{approvalId}/decision | Approve or reject a held action | decision (approve or reject), reason | approval record, audit entry id |

Rules:

1. A human token is generated at backend start, printed to the terminal and entered once in the UI. It is held in browser memory only, never in localStorage, sessionStorage or a cookie, so a page refresh asks for it again.
2. The planner, router and adapters have no access to that token and no code path to this route.
3. The route is mounted on a separate router, with its own dependency check, and the approval decision is recorded with actor human.
4. Limitation, stated plainly. Same machine and same process, so this is a code path and token separation, not an operating system boundary. The Security and Safety Spec says so.
5. An approval applies to one action hash only. It expires if the action's arguments change.

## 6. WebSocket events

Endpoint /ws/runs/{runId}. Server to client only.

| Event | Payload |
|---|---|
| runStarted | runId, mode, scope summary |
| planProposed | step, tool, target, profile, rationale, basedOn |
| gateDecision | step, ALLOW or DENY or HOLD, reason |
| approvalRequested | approvalId, action summary, reason held |
| approvalDecided | approvalId, decision, actor |
| actionStarted | step, tool, profile, mode |
| actionProgress | step, percent if known, message |
| actionFinished | step, status, duration, findingsCreated |
| actionFailed | step, status, error summary |
| findingCreated | findingId, title, severity, status |
| findingRejected | findingId, reason |
| llmCall | role, model, label (LIVE or REPLAY) |
| runStopped | stopReason |
| reportReady | reportId |

## 7. Error format

```json
{ "error": { "code": "outOfScope", "message": "Target is outside the registered scope.", "details": {}, "requestId": "string" } }
```

Draft codes: invalidRequest, unauthorized, outOfScope, heldForApproval, actionDenied, notFound, conflict, toolFailed, toolTimedOut, llmFailed, rateLimited, importRejected, auditInvalid, internal. HTTP statuses follow the usual meanings. Error messages never include secrets, raw tool output or stack traces.

## 8. Not implemented

Schema, endpoints, events and the human token mechanism are all unbuilt.
