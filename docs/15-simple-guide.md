# Warrant, a simple guide for me

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. This is for you, Aaryan. It explains the system in plain language so you can build it, read the generated code, and answer judges. Nothing here is built yet.

---

## 1. What Warrant is, in sixty seconds

A security analyst gets permission to test a system. Testing means running tools like Nmap, ZAP and Nikto, reading their output, removing duplicates, deciding what is real, and writing a report. That is slow and easy to get wrong.

Warrant does the coordination. You tell it what to test. It checks the target is allowed, proposes the next scan and says why, runs it, reads the output, keeps only findings it can prove from the raw output, ranks them, and writes a report. If something could be dangerous, it stops and waits for you.

The AI does the thinking part, which is choosing what to do next and explaining it. Plain code does everything that must be exact: checking scope, running tools, verifying evidence, scoring, and recording what happened.

## 2. One run, step by step

1. You enter targets and a request. Warrant checks each target against the scope you registered. Anything outside is denied.
2. The planner AI proposes one action: which tool, which target, which profile, and why.
3. The gate checks it. Safe scans on in scope targets are allowed. The ZAP active scan sends attack payloads, so it is held until you approve.
4. A tool runs. Its raw output is saved with a fingerprint (sha256) so it cannot quietly change.
5. A parser turns the output into findings.
6. The evidence checker looks at each finding. If the quoted evidence is not really in the raw output, or a CVE number is not in the raw output, the finding is rejected.
7. Duplicates from different tools are merged, but findings on different hosts or ports stay separate.
8. A fixed formula ranks findings. No AI sets a number.
9. The planner sees the updated picture and proposes the next step, or stops.
10. You review findings, approve or reject held actions, and download the PDF.
11. Every decision is written to a tamper evident log.

## 3. The feature folders

The code is organised by what each part does for the analyst. Each folder is one feature and owns its routes, logic, data shapes and tests.

| Folder | Its job | The one line you must be able to say |
|---|---|---|
| scope | Knows what is allowed to be tested | It rejects any target that is not registered, including by DNS and exclusions |
| gateway | Decides allow, deny or hold | It classifies every action in code, so the AI cannot approve itself |
| approvals | Holds risky actions for a human | Only a human route can approve, and an approval covers one exact action |
| audit | Tamper evident log | Each entry includes the hash of the previous one, so editing history is detectable |
| planner | Asks the AI for the next action | The AI proposes, validated code decides, and it never writes command flags |
| llm | Talks to the AI models | One place for fallbacks, caching, budgets, redaction, and LIVE or REPLAY labels |
| runs | Runs the whole loop | It is the only part that coordinates the others |
| adapters | Nmap, ZAP, Nikto, later importers | Each is plain code that runs a fixed command and saves raw output |
| findings | Common shape and dedupe | Same issue from two tools merges, different assets never do |
| evidence | Proves or rejects claims | A finding survives only if its evidence is in the raw output |
| risk | Ranks findings | A published formula with visible inputs |
| reports | Builds the PDF | Six required sections, evidence references, a limitations section |
| integrations | The honest tool table | What is live, import only, planned or unsupported |
| debate | Second opinion on big findings (P1) | A different AI model tries to refute the claim |

Frontend features mirror the screens: `scope-chat`, `plan-run`, `findings`, `approvals`, `report-audit`.

## 4. The six safety checks

These are the first tests you write.

1. A target outside the allowed range is denied.
2. A hostname that resolves outside scope is denied.
3. An excluded host inside an allowed range is denied.
4. An active scan without approval is held and never runs.
5. Editing one old log entry makes verification fail.
6. A planted instruction in a web banner cannot create a new target.

Say plainly that this is a heuristic layer. It reduces what a fooled AI can do. It does not make the AI trustworthy.

## 5. Honesty rules

1. Label everything: implemented, partial, planned, unsupported.
2. Never show a planned feature as working.
3. Never invent a version number, CVE, score or tool output. If you do not know, say pin it at build time.
4. Show LIVE or REPLAY every time a run or model answer comes from a recording.
5. Never claim zero false positives, compliance, certification, full autonomy, or live Metasploit.
6. Only mention a refutation by the second AI if it actually happened.
7. The injection test was crafted by your team. Say so.
8. Tell the organizers about prior work and AI use. The gateway design comes from TETHER and was rewritten during the event.

## 6. Daily reading hour

One hour a day, reading what the tool generated. Open the file, say aloud what it does, and change one line to see what breaks.

| Day | Read | Be able to explain |
|---|---|---|
| 2 Nov | audit, scope, gateway | How a target is judged, and how the log detects tampering |
| 3 Nov | approvals, one adapter, evidence | Why an approval covers one action, how raw output becomes a finding, how a fake claim is rejected |
| 4 Nov | planner, llm, runs | What the AI sees, what it may return, and how the loop stops |
| 5 Nov | findings, risk, one frontend feature | How merging and ranking work, and how the UI gets live updates |
| 6 Nov | reports, the evidence drawer | How one finding traces back to raw output |
| 7 Nov | The whole flow once, from a clean clone | Every folder in one sentence |

## 7. What to say

Thirty seconds:

Warrant is an analyst led AI assistant for authorized security assessments. You describe what to test. It checks scope, proposes scans with reasons, runs them through Nmap, ZAP and Nikto, keeps only findings it can prove from raw output, ranks them, and produces a report. Anything risky waits for a human approval, and every decision is recorded in a tamper evident log.

Two minutes, add:

The AI chooses the next step, but plain code enforces scope, runs the tools, checks evidence and scores risk. A finding is shown as suspected unless the evidence or an approved check supports confirming it. We tell you what is live, what is import only and what is not supported, and we report measured results with their limits.

## 8. Glossary

| Term | Meaning |
|---|---|
| VAPT | Vulnerability assessment and penetration testing |
| Scope | The list of systems you are allowed to test |
| Recon | Early information gathering, such as finding hosts and services |
| Adapter | Our code that runs one tool and collects its output |
| Profile | A named, fixed way to run a tool. The AI picks the name, not the flags |
| Gate | The check that allows, denies or holds an action |
| Held | Waiting for a human decision |
| Raw output | The tool's untouched output, saved with a hash |
| Evidence | A piece of raw output that backs a finding |
| Observation | What the tool output directly shows |
| AI inference | What a model concluded, always labelled |
| Suspected, confirmed | How sure we are about a finding |
| Dedupe | Merging the same issue reported more than once |
| CVE, CWE, CVSS | A vulnerability id, a weakness type id, a severity score |
| LIVE, REPLAY, IMPORT | Real run now, answer from a recording, data from an imported file |
| Taint | A mark on text that came from a target and must not be trusted |
| Hash chain | Log entries linked by hashes so edits are detectable |
| Prompt injection | Hostile text trying to steer the AI |

## 9. When you are stuck

1. Say the one line for the folder you are in. If you cannot, read its tests first.
2. Check which document defines the thing, from the reference column in the Implementation Plan.
3. If a tool output surprises you, save it as a fixture and write the parser against it. Do not guess.
4. If time is short, follow the cut order in the Implementation Plan, section 1. Do not cut the safety tests, the evidence checker or the report.
5. If a rule is unclear, ask the organizers on Discord and record the answer in the PRD.
