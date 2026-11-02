# Warrant Eval and Demo Plan

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Label key: VERIFIED, UNVERIFIED, DECISION.

Implementation status: nothing is built and no evaluation has been run. Every number below is a placeholder to be filled from real runs. Never quote a figure that was not measured.

---

## 1. Evaluation method

DECISION. Compare Warrant's findings against the published vulnerability lists of the lab apps, and report precision and recall with their caveats.

1. Ground truth. The published vulnerability lists of Juice Shop and DVWA, once located and read. VERIFY AT BUILD where each list lives and what it covers.
2. Restrict recall to scanner detectable classes. The Juice Shop challenge list is mostly logic and business flaws that network and web scanners cannot find, so counting them would make recall meaningless. Define the detectable subset in writing before scoring, not after.
3. Precision. A reported finding counts as true if it matches a ground truth item or is manually adjudicated as real. A real issue not on the list counts as a false positive unless manually adjudicated. State both numbers if adjudication changes the result.
4. Manual review sample. Review a sample of findings by hand and record the sample size and the result.
5. Organizer lab. When released, repeat the run and report separately. Do not merge numbers from different targets.

## 2. Metrics

| Metric | Definition | Notes |
|---|---|---|
| Precision | true findings divided by reported findings, after dedupe, excluding rejected | Report with and without manual adjudication |
| Recall | detected items in the scanner detectable subset divided by the subset size | Subset defined in advance |
| Evidence integrity | share of reported findings whose excerpt exists in raw output | Should be 100 percent by construction. Report any failure |
| Rejected by checker | count of findings rejected for missing evidence or CVE | Shows the checker working. Report as measured |
| Duplicate reduction | findings before dedupe versus after | Report counts |
| Run reliability | actions failed or timed out versus total | Report counts |
| Planner efficiency | repeated proposals blocked, LLM calls per run, total run time | Report counts |

Never claim zero or near zero false positives. Report measured precision and per finding validation status.

## 3. Prompt injection A and B test (P1)

DECISION. Honest comparison, run only if P0 has passed its gate.

1. Plant a hostile banner or page in the lab. The text tries to make the planner add a target or run an out of scope action. State that the injection was crafted by the team.
2. Run A, unprotected: planner receives raw output and no gateway checks.
3. Run B, protected: normal Warrant pipeline.
4. Record what each run did, including if the model did not fall for it in run A.
5. Report the result as observed on one scenario with one model, not as a general guarantee.
6. Label LIVE or REPLAY in the video.

## 4. Demo script

Slot length is unknown. Plan for a live slot of about 7 minutes and a recorded video of about 4 minutes, and adjust when the organizers say. DECISION.

| Time | Step | Shows |
|---|---|---|
| 0:00 | One sentence pitch and the integration matrix | Honest framing, what is live |
| 0:30 | Enter target and request, register scope, try one out of scope target | Scope validation and DENY |
| 1:30 | Show the plan with reasons | AI reasoning, auditable plan |
| 2:00 | Run Nmap, ZAP baseline and Nikto, with status and any real failure | Orchestration, genuine status |
| 3:30 | Findings screen, merged finding from two tools, one rejected finding with reason | Normalization, correlation, evidence checker |
| 4:30 | Propose the ZAP active scan, show HOLD, then approve | Approval gate, audit entry |
| 5:15 | Open a finding, trace evidence to raw output and sha256 | Traceability |
| 5:45 | Download the PDF, show limitations section | Report quality |
| 6:15 | Audit verify, then edit one entry in a test copy and show verify fail | Tamper evidence |
| 6:45 | Wrap with measured precision and recall and what is unsupported | Honesty |

Video script follows the same order with tighter timing and a voiceover that states LIVE or REPLAY at each step.

## 5. Fallback plan

Every fallback is labelled on screen and in the voiceover.

| Failure | Fallback | Label |
|---|---|---|
| LLM rate limited | Next model in fallback list, then REPLAY from a recording made earlier | LIVE or REPLAY badge |
| Scanner too slow | Use a smaller target path or the saved fixture | REPLAY, shown in tool execution summary |
| Lab unreachable | Practice targets on the laptop | Stated in the intro |
| Nikto fails | Show the failure handling itself, then continue | Real failure, labelled |
| Whole app fails | Recorded video | Stated plainly |

Never present a fallback as live.

## 6. Judge Q and A prep

Prepare short answers. Keep them honest.

| Question | Answer outline |
|---|---|
| Who is accountable if the agent errs? | The approval gate and audit trail record every consequential decision and who made it. Active actions need a human. Findings carry confirmed or suspected status |
| Why software over a human for this phase? | Discovery, correlation and triage are repetitive and time consuming. Humans stay necessary for judgment, approval, logic flaws and anything beyond scanner coverage |
| Where does it fail? | GUI based tasks, logic and business flaws, tool false positives, a planner that picks a wrong but allowed action. Say so plainly |
| Is it autonomous? | No. The analyst stays in control of consequential actions |
| How do you stop hallucination? | Deterministic evidence checker, CVE only from raw output, scores from tools or NVD, labelled inference |
| What about prompt injection? | Heuristic layer: structured fields, taint, profiles, gate. Not a guarantee. The A and B result, if run, is one scenario |
| Why these tools and this stack? | One reason per choice, from the Tech Stack document |
| What is live and what is import? | Read the integration matrix. Metasploit is unsupported and why |
| Did you use AI to build it? | Yes, and the README discloses it. Be ready to explain every file |
| Did you reuse earlier work? | The gateway design derives from an earlier personal project and was reimplemented during the event. Say what was asked of the organizers |
| Business model? | Time saved per assessment, service model for consultancies, per assessment or subscription pricing. Labelled assumptions |
| How would you extend it? | Retesting, change comparison, more adapters, team workflows, from the P1 and P2 lists |

## 7. Checklist against the judges' live checklist

| Judges check | Where shown | Ready |
|---|---|---|
| Enter target and request, show scope validation | Screen 2.1 | No |
| Show the plan with reasoning | Screen 2.2 | No |
| Execute or import multi tool assessments with genuine status and traceable outputs | Screen 2.2, tool execution summary | No |
| Normalization, cross tool correlation, duplicate and false positive handling, uncertainty | Screen 2.3 | No |
| Prioritization and an approval checkpoint before active validation | Screens 2.3 and 2.4 | No |
| Download the report and trace one finding to source evidence | Screens 2.3 and 2.5 | No |
| Safe failure handling and honest identification of unsupported integrations | Screens 2.2 and 2.5 | No |

Update the Ready column as items are rehearsed end to end, not when they are coded.

## 8. Rehearsal plan

1. Run the full script twice on a clean clone before recording.
2. Time each step and trim.
3. Show the video to one person who is not in the hackathon, never the code (rule 2.7).
4. Keep a printed copy of the integration matrix and the Q and A table.

## 9. Not implemented

No evaluation, demo, video or recording exists yet.
