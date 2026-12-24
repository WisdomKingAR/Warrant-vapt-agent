# Warrant Submission Pack

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Label key: VERIFIED, UNVERIFIED, DECISION.

Implementation status: nothing is built. This pack is an outline to fill from real results.

---

## 1. Mandatory submission items

VERIFIED (hackathon rules). Missing any one disqualifies.

1. PPT on a Google Drive link, viewable by anyone with the link.
2. Demo video on a Drive link, showing functionality, features and implementation.
3. GitHub repository with source and a README covering project, features, setup and execution.

Window: 4 Nov 12:00 AM to 7 Nov 11:59 PM IST. DECISION. Submit by the evening of 7 Nov, not at midnight, and test every link in a private browser window.

## 2. README outline

1. Warrant, an analyst led AI VAPT agent. One line tagline.
2. Project. What it is and the problem it addresses, two short paragraphs.
3. What it does today. Only implemented features.
4. Planned and not implemented. Separate list.
5. Features table with status: implemented, partial, planned, unsupported.
6. Integration matrix (section 3).
7. Architecture. Diagram and a short paragraph, link to the Architecture document.
8. Quick start and setup. Aim for under five minutes from clone to a first registered scope on practice targets. Prerequisites, clone, environment file, one command to start the compose stack, how to open the UI.
9. Execution. How to register scope, start a run, approve a held action, generate the report. Include the REPLAY mode instructions.
10. Dependencies and versions, recorded at build time.
11. Licences. Third party tools, libraries and models with licences once checked.
12. AI usage disclosure (section 4).
13. Derivation note (section 5).
14. Safety and ethics. Authorized targets only, scope enforcement, approval gate, audit trail.
15. Limitations. What it cannot find, known failures, what the gateway does not protect against.
16. Evaluation results. Measured numbers only, with caveats, or the sentence: not yet measured.
17. Documents. Links to the fifteen documents in docs, starting from docs/README.md.
18. Contact and author.

Rules: setup must be tested on a clean clone before submission. No secrets in the repo. No claim without a status.

## 3. Integration matrix template

Fill on 7 Nov from what is demonstrated. Update this last.

| Tool | Status | Mode | Notes |
|---|---|---|---|
| Nmap | Live (planned) | LIVE | Fill after build |
| OWASP ZAP | Live (planned) | LIVE | Fill after build |
| Nikto | Live (planned) | LIVE | Fill after build |
| OpenVAS or Greenbone | Import only (P1, planned) | IMPORT | Fill after build |
| Nessus | Import only (P1, planned) | IMPORT | Commercial, not run live |
| Burp Suite | Import only (P1, planned) | IMPORT | Commercial |
| Metasploit | Not supported in this build | none | Heavy image, needs PostgreSQL and an RPC daemon, some modules unsafe in check mode. UNVERIFIED details |
| Nuclei | Optional extra (P2, planned) | LIVE | Not one of the seven |

Replace every planned entry with the real state. If something was not built, say not built.

## 4. AI usage disclosure

Draft. Adjust to what really happened.

> Warrant uses LLMs by API for planning and, where enabled, for finding review. Models used: <list models and providers, with LIVE or REPLAY noted for any recorded demo runs>. Tool execution, evidence checking, scope enforcement, risk scoring, deduplication, the approval gate and the audit trail are deterministic code. AI coding assistance was used to write significant parts of the source code and all project documents. The author reviewed the code and can explain the architecture and each file.

## 5. Derivation note

> The gateway design (scope registry, action gate, approval queue, hash chained audit trail) derives from the author's earlier personal project, TETHER. The gateway code in this repository was reimplemented during the event period from the problem statement requirements. No benchmarks from TETHER are claimed.

Update this line with the organizers' answer on prior code once received.

## 6. PPT outline

DECISION. Plain white, ten slides or fewer.

1. Title, name and subtitle, tagline.
2. Problem. Manual coordination, correlation and reporting, plus the fabrication and scope risks.
3. Solution in one picture. The flow diagram.
4. Architecture. Components and trust boundaries.
5. What is live. Integration matrix, honest.
6. How the agent decides. Planner, reasons, gate, memory.
7. Why you can trust a finding. Evidence checker, confirmed or suspected, observation versus inference.
8. Safety. Scope, approval gate, audit chain, six tests, what it does not protect against.
9. Results. Measured precision and recall with caveats, severity chart, sample report page.
10. Business and next steps. Time saved, service model, pricing, labelled as assumptions. Roadmap from P1 and P2.

Keep one backup slide with the Q and A table. Keep a flow diagram and architecture diagram ready as separate images.

## 7. Video script

Target about 4 minutes. DECISION. Follow the demo script order in the Eval and Demo Plan.

1. Opening, 15 seconds. Name, one sentence problem, one sentence what it is.
2. Scope and out of scope denial.
3. Plan with reasons.
4. Tool runs with real status. State LIVE or REPLAY.
5. Findings, merge, rejected finding with reason.
6. Active scan held, approval, audit entry.
7. Evidence trace, report download.
8. Audit verify.
9. Close with measured results, the integration matrix and what is unsupported.

Rules: voiceover states LIVE or REPLAY at each step. No fabricated results. Do not show confidential organizer data unless allowed. Upload to Drive, set viewable by anyone with the link, and test the link.

## 8. Final submission checklist

| Item | Done |
|---|---|
| Repo is public or accessible as the rules require, README complete | No |
| Setup tested on a clean clone | No |
| No secrets in repo or history | No |
| Integration matrix matches what is demonstrated | No |
| AI usage disclosure and derivation note updated | No |
| Third party code and licences listed | No |
| Commit history intact, no squash | No |
| PPT uploaded to Drive, link opens for anyone | No |
| Video uploaded to Drive, link opens for anyone | No |
| Sample PDF report generated from practice targets and included | No |
| Architecture overview, human approval demonstration and audit trace shown | No |
| Organizer answers recorded in the README | No |
| Links tested in a private browser window | No |
| Submitted before the final evening, confirmation saved | No |

## 9. Not implemented

Everything in this pack is an outline until the build produces real results.
