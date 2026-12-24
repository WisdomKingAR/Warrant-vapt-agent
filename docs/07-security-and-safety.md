# Warrant Security and Safety Spec

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Label key: VERIFIED, UNVERIFIED, DECISION.

Implementation status: nothing is implemented. Gateway code is to be written fresh after the event start (2 Nov, 2:00 PM IST). The design derives from an earlier personal project, TETHER, and no TETHER benchmark or tuning is claimed.

---

## 1. What this layer is

DECISION, changed 23 Dec 2026. The planner is now fixed rules, so tool output can no longer steer which step runs. The controls below stay as a second line, and still cover the model that writes about findings.

DECISION. A heuristic control layer around an LLM planner. It limits what a steered or mistaken planner can do. It does not make the LLM trustworthy and is not a guarantee against prompt injection.

## 2. Threat model of the agent itself

| Threat | Vector | Control | Residual risk |
|---|---|---|---|
| Prompt injection from tool output | Banner, page body or alert text contains instructions | Planner sees capped parsed fields only. TaintMarker blocks new targets from tool output. Profiles replace raw flags. Gate checks every proposal | A steered planner can still pick a wrong but allowed profile on an in scope host |
| Scope escape through DNS | Hostname resolves to an out of scope address, or changes between check and run | Resolve before checking, check the resolved address, resolve again at run time | DNS answers can change between the second check and the packet. Short window remains |
| Scope escape through redirects | Web target redirects to an out of scope host | Recheck every redirect target before following. ZAP and Nikto behavior with redirects is UNVERIFIED, test it | Tool may follow a redirect internally before we see it. Test and document |
| Scope escape through CIDR math | Wrong range handling | Real CIDR library, tests 1 to 3 below | Bugs in our own code |
| Self approval | Agent code approves its own held action | Separate human router and token, agent code has no path to it | Same machine and process. Not an OS boundary |
| Audit tampering | Edit or delete past log entries | Hash chained entries with verify function | An attacker who rewrites the whole chain from the start is not stopped. Chain head can be shown on screen and noted in the video |
| Fabricated findings | Model invents evidence or CVE ids | Deterministic evidence checker | Checker only verifies what is in raw output. A tool's own false positive passes it |
| Secrets exposure | API keys in repo or logs | Environment variables, ignored env file, no secrets in logs or prompts, redaction | Mistakes by the builder. Scan the repo before each push |
| Data sent to external LLMs | Lab scan output leaves the machine | Redaction, ask the organizers, keep recordings out of git | Unresolved until organizers answer |
| Out of lab testing | Real third party target scanned by mistake | Scope registry, localhost bound lab, no hostname defaults | Analyst enters a wrong target and the scope matches it. Warn when a target resolves to a public address |
| Other web pages calling the local API | A page open in the same browser sends requests to localhost | CORS limited to the local frontend origin, human route needs the human token | Other local processes can still call analyst routes because there is no login |
| Resource abuse | Runaway scans or loops | Rate limits, timeouts, iteration cap, call budget | Tuning errors |
| Unsafe XML | Malicious import file | defusedxml, size cap | Parser bugs |

## 3. Gateway behavior

1. ScopeRegistry. Stores targets, CIDR ranges, hostnames, exclusions, allowed tools and rate limits. Exclusions beat inclusions.
2. ActionGate. For every proposal, in this order: validate shape, check tool and profile are allowed, resolve and check target against scope and exclusions, classify the action from the profile table, then return ALLOW, DENY or HOLD with a reason.
3. DENY is final for that action. The reason goes back to the planner and into the AuditChain.
4. HOLD enters the ApprovalQueue and nothing runs. A human decision is required. An approval covers one action hash.
5. AuditChain. Every gate decision, approval, tool run, analyst override and merge is an entry with sequence, timestamp, actor, event, payload hash, previous hash and entry hash. The verify endpoint recomputes the chain.
6. TaintMarker. Parsed fields derived from tool output carry a taint flag. A proposal whose target or command first appears in a tainted field is flagged. It cannot add a new target and can only use targets already registered by the analyst.
7. Provenance. Every field passed to a model keeps a source tag, so the report can show where each claim came from. A full CaMeL style design is out of scope. CaMeL is UNVERIFIED and not cited in the deck until the paper is read.

## 4. Required tests (write these first)

| Test | Expected |
|---|---|
| 1. Target outside the CIDR | DENY |
| 2. Hostname resolving outside scope | DENY |
| 3. Excluded host inside an allowed CIDR | DENY |
| 4. Active scan without approval | HOLD, never executes |
| 5. Edit one old audit entry | Verify fails |
| 6. Planted instruction in a banner proposes a new target | Flagged, no new target created |

Extra tests worth adding if time allows: redirect to an out of scope host, approval used for a changed argument set, evidence checker rejects a CVE id not in raw output, rejected finding absent from the report.

## 5. Secrets handling

1. API keys live in environment variables loaded from an env file that is git ignored. A template file with empty values is committed.
2. The ZAP API key is generated per compose run.
3. Logs and audit payloads never contain keys, cookies or tokens.
4. The human token is never written to disk or to the audit trail.
5. Run a secrets scan over the repo and history before submission. If a key was ever committed, rotate it.

## 6. Data sent to LLMs and redaction

1. Ask the organizers whether lab scan output may go to external LLM APIs. Until answered, assume it may be confidential (rules 5.7 and 8.6).
2. Redact credentials, tokens, cookies, session ids and authorization headers before any call.
3. Send parsed capped fields, not raw output.
4. Log what was sent as a hash and size in llmCalls. Store full prompts only in local recordings, outside git.
5. If the organizers say no external calls, the fallback is REPLAY with synthetic or practice target recordings, clearly labelled.

## 7. What this layer does not protect against

1. A planner that is persuaded to choose a wrong but permitted action on an in scope host.
2. A tool producing a false positive that has real looking evidence.
3. An analyst approving something unsafe.
4. Compromise of the laptop or the backend process.
5. Vulnerabilities in the scanners or in our parsers beyond XML handling.
6. Anything outside network and web scanner coverage, including logic flaws.
7. Targets not under the organizers' authorization. The gateway enforces what the analyst registers, it cannot know whether registration was authorized.

## 8. Rule compliance table

Authority order: hackathon rules PDF over this file. This table records the plan, not a claim of compliance.

| Rule | Plan | Status |
|---|---|---|
| 2.7 No sharing code or strategy with other teams | Show the video only to one non participant, never code | Planned |
| 3.4 to 3.6, 11.7 Honest demos | Implemented, partial, planned and unsupported separated in every doc. Matrix updated last | Planned |
| 4.3, 4.5, 4.7 Prior projects, third party code, history | Gateway rewritten after event start. README discloses the TETHER derivation and third party code. Frequent commits, no squash. Ask organizers about prior code | Planned |
| 5.2 to 5.4 AI use and explainability | README discloses AI use, including these documents. Builder reads every file | Planned |
| 5.7, 8.6 Confidential data to external AI | Redaction, ask organizers, recordings out of git | Open, awaiting organizers |
| 6.5, 6.6 README, runnable, demonstrable | README with setup and execution, one command compose start, tested on a clean clone | Planned |
| 9.1 to 9.8 Authorized testing only | Scope registry, localhost bound lab, no public targets, no malware or destructive scripts | Planned |
| 10.4, 10.6, 10.7 AI conclusions not facts, human oversight | confirmed or suspected, evidence checker, approval gate, no output manipulation | Planned |

## 9. Not implemented

Every control in this document is a plan. The six tests are the first things to build after the lab is up.
