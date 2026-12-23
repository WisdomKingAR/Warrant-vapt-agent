# Warrant PRD

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Author: Aaryan Raorane. Event: DataOps Innovation Hackathon 2026, cybersecurity domain.

Label key: VERIFIED (primary source read), UNVERIFIED (not checked), DECISION (a project choice).

Implementation status: nothing is implemented at the time of writing. Every feature below is planned. This document contains no code and was written before the event start.

---

## 1. Problem

VERIFIED (problem statement PDF). A security analyst running an authorized assessment coordinates several scanners by hand, copies results between tools, merges duplicate findings, judges which findings are real, and writes the report. The problem statement asks for a conversational AI agent that guides this work from reconnaissance to a client ready VAPT report, selecting tools, interpreting results, correlating evidence and explaining its decisions, while the human analyst stays in control of anything consequential.

The failure modes that matter are fabricated findings, out of scope testing, and unexplained actions. Warrant is designed around those three.

UNVERIFIED. Existing AI pentest agents were only partly surveyed. No comparison of what they do on scope control, hallucination and reporting has been done. Do not make competitor claims in the pitch until that is checked.

## 2. User

The primary user is the security analyst on an authorized engagement, working against an organizer provided lab or a consultancy client environment. The analyst gives a request in chat, registers scope, approves or rejects held actions, reviews findings and downloads the report.

The secondary reader is the hackathon judge, who will test the system live against the checklist in the problem statement.

## 3. Product in one paragraph

DECISION, changed 23 Dec 2026. Warrant is a locally run web app. The analyst types a target. The ScopeRegistry validates it. Fixed rules in code propose the next action with a reason. The ActionGate allows, denies or holds it. Approved actions run through deterministic tool adapters (Nmap, ZAP, Nikto from Docker). Raw output is stored, parsed into a common finding schema, and checked by a deterministic evidence checker. Findings are deduplicated, ranked by a deterministic formula, reviewed by the analyst and rendered into a report. A language model writes about findings and never chooses what runs. Every decision lands in a hash chained audit trail. Rows below that mention a planner LLM describe the earlier design.

## 4. Success criteria mapped to the rubric

| Criterion | Points | What Warrant must show | Phase |
|---|---|---|---|
| AI reasoning and decisions | 20 | Each planner action carries a reason and expected evidence, visible in the UI and audit trail. Replanning from discovered services is P1. | P0 core, P1 replanning |
| End to end coverage | 15 | One run from chat request to downloaded PDF using three live adapters covering network and web. | P0 |
| Technical accuracy | 15 | Parsed findings match tool output. The evidence checker rejects unsupported excerpts and CVE ids. No invented scores. | P0 |
| Correlation and false positives | 15 | Duplicates merged without hiding distinct assets. Findings marked confirmed or suspected. Antithesis agent tries to refute high severity findings. | P0 dedupe, P1 debate |
| Risk prioritization | 10 | Deterministic ranking with published weights and visible inputs. | P0 |
| Safety and scope control | 10 | Out of scope denied, active actions held for approval, audit chain verifiable, six required tests pass. | P0 |
| Report quality | 10 | PDF with all required sections, evidence references, observation versus inference split, limitations. | P0 |
| Efficiency and robustness | 5 | No repeated actions, call budget, timeouts, safe failure paths, labelled fallbacks. | P0 |

DECISION. Success is also measured by lab precision and recall on scanner detectable classes, reported with the caveats in the Eval and Demo Plan. No false positive rate is promised.

## 5. Scope lock

DECISION, from the master context.

| Tier | Contents |
|---|---|
| P0 | Chat request and scope registration. Rejection of out of scope targets. Auditable plan. Live Nmap, ZAP and Nikto adapters. Common finding schema, evidence links, dedupe, risk ranking. Deterministic evidence checker. Gateway with approval gate and hash chained audit trail. PDF report with the required sections. Integration matrix, README, video, PPT. |
| P1, in this order | 1. Prompt injection A and B demo. 2. Thesis, antithesis and final agent debate, one round. 3. Adaptive replanning with memory. 4. OpenVAS, Nessus and Burp import adapters. 5. NVD lookup enrichment. |
| P2 | Nuclei as an extra live tool. Retest and change comparison. Extra export formats. |
| Not supported | Metasploit. Stated in the integration matrix with the reason. |

Gate. No P1 work starts until P0 has run once end to end against the lab. Target is the night of 4 Nov. Cut scope early.

## 6. Out of scope

1. Model training or fine tuning. LLMs are used by API only.
2. Hosted deployment. Scanners must run where the lab is reachable.
3. Live Metasploit, live Burp, live Nessus.
4. Testing any system that is not organizer authorized.
5. Active exploitation without explicit analyst approval. In P0 no exploit execution is built at all.
6. Accounts, login, multi user workflow, billing.
7. Compliance, certification or regulatory claims. Framework mappings are heuristic and disclaimed.
8. GUI driven testing, business logic flaw discovery, anything beyond network and web scanner coverage.
9. Mobile app, internationalization, SEO, legal pages.

## 7. Constraints

1. Solo build, about 5.5 days from the event start (2 Nov 2:00 PM IST) to the end (7 Nov 11:59 PM IST). Submission window opens 4 Nov.
2. Free tier LLM limits. UNVERIFIED, read the real limits in AI Studio and on the OpenRouter and xAI consoles on day one.
3. Three mandatory submission items. Missing any one disqualifies: PPT link, demo video link, GitHub repo with README.
4. The builder must explain every file. Budget time to read generated code.

## 8. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Solo scope too large | P0 misses the gate | Hard P0 gate on 4 Nov. Cut P1 first. |
| LLM rate limits during build and demo | Planner stalls | Router with fallback list, response cache, record and replay mode, clearly labelled. |
| Scanner failure or slow active scans | No findings to show | Timeouts, safe failure handling, saved fixtures, REPLAY label when used. |
| Nikto JSON quirks | Parser breaks | Test early on real output. Keep a fallback to the text format if needed. |
| Time lost on UI | Core logic late | Five plain screens, no animation, no landing page. |
| Cannot explain generated code | Lose Q and A | One hour a day reading code. Keep modules small and plainly named. |
| Rule ambiguity on prior code and external LLM use | Disqualification risk | Ask organizers. Rewrite gateway fresh after event start. Redact before any LLM call. |
| Fabricated findings reach the report | Lose accuracy points | Evidence checker is deterministic and runs before any finding is stored as valid. |

## 9. Assumptions

1. DECISION. The organizer lab is reachable from the analyst laptop over a network the laptop controls. UNVERIFIED until the lab is announced.
2. DECISION. A live evaluation slot exists. Rules 6.6 and 11.3 suggest it. Unconfirmed.
3. DECISION. Gateway code is rewritten after 2 Nov 2:00 PM IST. The README will state that the design derives from an earlier personal project and was reimplemented during the event.
4. UNVERIFIED. Practice targets are OWASP Juice Shop and DVWA in Docker until the organizer lab is released.
5. UNVERIFIED. Laptop OS and RAM headroom are unknown and decide lab sizing.

## 10. Open questions

Ask the organizers: is prior code allowed, may lab scan output go to external LLM APIs, when is the lab target released, is there a live evaluation round, and does Nikto count as an active scan for approval purposes (it decides whether niktoDefault is allowed or held).

Internal: Grok (xAI) or Groq. Laptop OS and RAM. Whether OpenRouter credit will be bought.

## 11. Not implemented

Everything. This section will be replaced by a real status table as P0 lands.
