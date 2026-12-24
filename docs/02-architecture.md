# Warrant Architecture

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Label key: VERIFIED, UNVERIFIED, DECISION. Authority order when sources conflict: problem statement PDF, hackathon rules PDF, master context section 4, everything else.

Implementation status: nothing is implemented. All components below are planned.

---

## 1. Principle

DECISION, changed 23 Dec 2026. Deterministic code proposes and disposes. Tool adapters are plain code, not agents. The planner is a set of fixed rules (`planner/rules.py`): Nmap service detection on each host, then ZAP passive on each web service, then Nikto and the ZAP active scan, both held for approval. Every proposal passes through the ActionGate before it can run, and anything a tool returns is treated as untrusted data. No model is involved in choosing a step. Where later sections say the planner is an LLM, or give it a call budget, they describe the earlier design.

## 2. Component flow

```
Analyst chat request
  -> ScopeRegistry validates targets and exclusions
  -> Planner (fixed rules) proposes next action with a written reason
  -> ActionGate: ALLOW, DENY or HOLD (reason logged to AuditChain)
        HOLD -> ApprovalQueue -> human decision -> logged
  -> Adapter runs (Nmap, ZAP, Nikto, or an importer), raw output stored
  -> Parser normalizes to the finding schema (output marked untrusted)
  -> Evidence checker rejects unsupported claims
  -> Deduplication and correlation across tools
  -> Risk ranking (deterministic)
  -> P1: thesis, antithesis, final agent on findings above a threshold
  -> Human review in the UI
  -> Report generator (Jinja2 and WeasyPrint) -> PDF
```

Loop. After each parsed result the planner is called again with updated RunState until a stop condition fires (section 6).

## 3. Components

| Component | Responsibility | Phase |
|---|---|---|
| ScopeRegistry | Targets, CIDR ranges, hostnames, exclusions, allowed tools, rate limits. Real CIDR math. Resolves hostnames before checking and rechecks after redirects. | P0 |
| Planner | Fixed rules. Read RunState, return one structured action proposal. | P0 |
| ActionGate | Classifies the action (passive, active, intrusive) from tool and arguments in code, then returns ALLOW, DENY or HOLD. | P0 |
| ApprovalQueue | Holds active actions. Human only approve endpoint. The agent process has no route to approve its own request. | P0 |
| AuditChain | Append only log. Each entry hashes the previous entry. Verify function detects tampering. | P0 |
| TaintMarker | Marks tool output untrusted. A target or command first seen inside tool output cannot become a new target. | P0 |
| Adapters | Nmap, ZAP, Nikto run live. Importers for OpenVAS, Nessus, Burp are P1. | P0 and P1 |
| Parsers | Convert raw output to the finding schema. Use defusedxml for all untrusted XML. | P0 |
| Evidence checker | Deterministic. Rejects findings whose excerpt or CVE id is not in the stored raw output. | P0 |
| Dedupe and correlation | Merge by dedupe key. Keep every source and every piece of evidence. | P0 |
| Risk ranker | Deterministic formula in section 7. | P0 |
| Debate agents | Thesis, antithesis, final. One round, severity threshold. | P1 |
| Report generator | Jinja2 templates rendered to PDF by WeasyPrint. | P0 |
| Model router | One module for all LLM calls. Fallback lists, cache, budget, record and replay. | P0 |

## 4. Data flow

1. The analyst submits a request and a target list. The ScopeRegistry stores approved targets, exclusions and asset impact ratings.
2. Backend builds RunState from the database and sends the planner structured fields only.
3. Planner returns a proposal. Pydantic validates it. One retry on invalid JSON.
4. ActionGate decides. The decision, reason and actor go to the AuditChain.
5. ALLOW runs the adapter. HOLD waits in the ApprovalQueue. DENY is recorded and the planner is told why.
6. The adapter writes raw output to a file under the run directory and records its sha256.
7. The parser reads the raw file and creates findings with evidence records. Each evidence record holds a raw reference and an excerpt.
8. The evidence checker verifies each excerpt exists at the raw reference and that cited CVE ids appear in the raw output. Failures set status to rejected with a reason.
9. Dedupe merges findings with the same key. Distinct assets stay separate.
10. The ranker computes priority. The analyst reviews in the UI.
11. The report generator reads findings, evidence, the audit trail and the tool execution summary and renders the PDF.

## 5. State and memory

DECISION. SQLite holds all state. Raw tool output sits in files, referenced by path and sha256.

| Table | Holds |
|---|---|
| scopes | Approved targets, exclusions, asset impact, allowed tools, rate limits |
| runs | Run id, analyst request, mode (LIVE or REPLAY), start and end, stop reason |
| actions | Proposed actions, gate decision, reason, action hash, status, duration, error |
| rawOutputs | Run id, tool, file path, sha256, capture time |
| findings | The schema in the API contract document |
| evidence | Evidence records linked to findings |
| approvals | Held action id, decision, approver, reason, timestamp |
| auditEntries | Sequence, actor, event, payload hash, previous hash, entry hash |
| llmCalls | Role, model, cache key, label (LIVE or REPLAY), token counts, timestamp |

Planner memory is a RunState summary rebuilt from these tables on every iteration, not accumulated free text. It contains: scope summary, tool allowlist, hosts and services and technologies parsed so far, actions taken with their hashes and outcomes, finding summaries (title, severity, asset, status), and remaining budgets. This is also the basis for P1 adaptive replanning with memory.

## 6. Planner loop controls

1. Action hash. hash of tool, normalized target and normalized arguments. A repeated hash is rejected and counted.
2. Maximum iteration count. Draft default 12 for P0. DECISION, tune after the first real run.
3. Per run LLM call budget, enforced in the router.
4. Per tool timeouts and a consecutive error threshold.
5. Graceful stop with a recorded reason. Stop reasons: goalMet, noNewActions, budgetExhausted, iterationLimit, repeatedProposal, errorThreshold, analystStop.

## 7. Risk ranking

DECISION. Draft weights. Not validated against any dataset. Shown in the UI with every input.

Base score. CVSS score if the tool or NVD supplies one, else a value mapped from the tool's own risk level (info 0, low 2.0, medium 5.0, high 8.0, critical 9.5). Mapping values are drafts. VERIFY AT BUILD how each tool reports severity. Nikto does not report a severity per finding to my knowledge (UNVERIFIED), so Nikto findings default to info or low and the analyst can override.

```
priority = min(10, base x exposure x exploitability x assetImpact x confidence)
```

| Factor | Values |
|---|---|
| exposure | reachable and unauthenticated 1.0, reachable after authentication 0.8, not directly reachable 0.5 |
| exploitability | exploit referenced in tool output or NVD data 1.0, none known 0.85 |
| assetImpact | set by the analyst at scope time. high 1.0, medium 0.85, low 0.7 |
| confidence | confirmed 1.0, suspected 0.7 |

Ties break on number of independent source tools, then on asset impact. No LLM sets any number. CVSS shown beside priority is the tool or NVD value, labelled with its origin. An AI estimated CVSS is P1 only and always labelled AI estimated.

## 8. Security boundaries

| Zone | Trust | Rule |
|---|---|---|
| Analyst and UI | Trusted | Only zone that can approve held actions |
| Backend gateway and database | Trusted | Enforces scope, approval, audit |
| Planner and debate LLMs | Untrusted proposers | Output validated, gated, never executed directly |
| Tool output and target content | Untrusted data | Parsed into capped structured fields. Never treated as instructions |
| Lab targets | Hostile by assumption | Banners and pages may contain planted text |

The approve endpoint is separate from all agent facing routes and is never exposed to any LLM. Detailed threat model is in the Security and Safety Spec. This layer is a heuristic control. It does not make an LLM trustworthy and is not sold as a guarantee.

## 9. Failure handling

| Failure | Behavior | Recorded in |
|---|---|---|
| Target out of scope | DENY, planner told reason, no run | AuditChain |
| Hostname resolves out of scope | DENY | AuditChain |
| Active action proposed | HOLD until human decides | ApprovalQueue, AuditChain |
| Approval rejected | Action cancelled, planner told | approvals, AuditChain |
| Tool timeout | Kill process, mark action timedOut, continue or stop by threshold | actions, report limitations |
| Tool crash or nonzero exit | Mark failed, keep stderr, continue | actions, report limitations |
| Malformed tool output | Parser error recorded, raw file kept, no findings created from it | actions |
| LLM returns invalid JSON | One retry, then mark the step failed | llmCalls |
| LLM rate limit | Backoff, next model in fallback list, then cache or REPLAY if enabled, labelled | llmCalls |
| Evidence check fails | Finding set to rejected with reason | findings, report limitations |
| Audit verify fails | UI shows tamper warning, report marks audit untrusted | AuditChain |
| Target unreachable | Mark action failed, planner may try another approved action | actions |

## 10. Where each rubric criterion is addressed

| Criterion | Addressed by |
|---|---|
| AI reasoning and decisions (20) | Planner contract, rationale field, RunState memory, P1 replanning and debate |
| End to end coverage (15) | Full flow in section 2 with three live adapters |
| Technical accuracy (15) | Evidence checker, parsers, no invented values |
| Correlation and false positives (15) | Dedupe rule, confirmed or suspected status, P1 antithesis |
| Risk prioritization (10) | Section 7 |
| Safety and scope control (10) | ScopeRegistry, ActionGate, ApprovalQueue, AuditChain, TaintMarker |
| Report quality (10) | Report generator and Report Spec |
| Efficiency and robustness (5) | Section 6 controls and section 9 failure handling |

## 11. Non functional requirements, load and scale

DECISION. Every number here is a draft estimate and UNVERIFIED until measured on the lab.

| Area | Requirement or estimate |
|---|---|
| Users | One analyst at a time on one machine. No concurrent runs in P0 |
| Run size | At most 30 planner iterations per run (section 6) |
| Run time | Bounded by tool timeouts: Nmap 300 seconds, ZAP 600, Nikto 600 per action. A full worst case run could take hours, so the demo run uses small targets and a trimmed plan. Measure real durations on day one and set the demo scope from them |
| Data volume | Raw outputs in the low megabytes per run. SQLite and flat files are enough |
| LLM load | A few tens of calls per run. The binding limit is the free tier daily request cap, not speed. Read the real limit on day one |
| Availability | Local tool. No uptime target. Recovery is restart plus rerun from stored raw files |
| Failover | None. Raw output files, the database file and recordings are the recovery material. Back them up before the demo |
| Monitoring | The actions, llmCalls and auditEntries tables are the run record. Structured logs carry the request id. No alerting |
| Security | Section 8 and docs/07-security-and-safety.md |
| Cost | Zero paid services. Free tier LLM keys, local Docker |

## 12. Trade offs and what to revisit

| Decision | What it buys | What it costs | Revisit when |
|---|---|---|---|
| LLM proposes, code disposes | Safety and explainability | Less flexible than a free agent | More tools make fixed profiles hard to maintain |
| Named profiles, no raw flags | Blocks command injection through model output | The planner cannot try clever tool options | Analysts need custom scan options |
| Single process, one action at a time | No concurrency bugs, simple audit order | Slow runs | Runs routinely exceed the time budget |
| SQLite and flat files | Zero setup, easy to explain | Single writer, no multi user | More than one analyst, or long running jobs |
| No login, local only | Less to build and explain | Any local process can use analyst routes | The tool leaves a single trusted machine |
| Deterministic ranking formula | Reproducible, explainable | Weights are unvalidated drafts | There is labelled data to tune against |
| One round of debate, high severity only | Saves LLM calls | Misses some false positives | Call budget allows more, or measured misses justify it |
| Two LLM families for thesis and antithesis | Less correlated errors, in principle | More keys and limits to manage | Free limits make it unworkable. Same family fallback is allowed but weakens the argument |
| Next.js as a client shell | Builder familiarity, file routing | Framework weight for little server use | Frontend grows or a lighter build is needed |
| WeasyPrint for PDF | No browser needed, HTML and CSS templates | System library setup, limited CSS support | Reports need features it lacks |
| REPLAY mode | Demo resilience against rate limits and failures | Risk of looking like a fake demo | Always label it. Drop it if labelling cannot be guaranteed |

If the system grows beyond a hackathon, the first changes would be: move adapters to worker containers behind a job queue, swap SQLite for a server database, add real authentication and roles, add parallel scans with per target rate limits, and sign the audit chain head so a full rewrite of the chain is detectable.

## 13. Not implemented

All of it. Planned but unbuilt as of this draft: every component in section 3.
