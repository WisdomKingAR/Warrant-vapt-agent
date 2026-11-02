# Warrant documentation index

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Status: planning documents only. No code exists. Reviewed 2 Nov 2026. Authority order when sources conflict: the problem statement PDF, then the hackathon rules PDF, then the master context section 4, then these documents.

Label key used everywhere: VERIFIED (primary source read or value computed), UNVERIFIED (not checked), DECISION (a project choice).

---

## 1. Reading order

| # | Document | Answers | Read when |
|---|---|---|---|
| 15 | Simple guide | How does it work, in plain language | First, and again on 7 Nov |
| 01 | PRD | What are we building and what is out | Before anything else |
| 02 | Architecture | How the parts fit, load, trade offs | Before writing any feature |
| 12 | Implementation plan | Build order, folder layout, schedule, cut rules | Daily |
| 03 | Tech stack | Which tools and versions | Day one, then when adding anything |
| 04 | Agent spec | What the AI may see and return, checker rules | Building planner, llm, evidence |
| 05 | Tool adapter spec | How each scanner is run and parsed | Building adapters |
| 06 | Finding schema and API | Data shapes, endpoints, events | Building any feature that stores or serves data |
| 07 | Security and safety | Threats, gate rules, the six tests | Before and during Phase 2 |
| 08 | Report spec | The PDF template | Building reports |
| 09 | UI spec | Screens and behavior | Building the frontend |
| 13 | design.md | Tokens, components, patterns | Every frontend session |
| 14 | Frontend guidelines | Frontend structure and rules | Every frontend session |
| 10 | Eval and demo plan | Evaluation, demo script, Q and A | From 5 Nov |
| 11 | Submission pack | README, PPT, video, checklist | From 6 Nov |

## 2. Key decisions

| Decision | Where |
|---|---|
| Name Warrant, repo warrant-vapt-agent | this file |
| LLM proposes, deterministic code disposes | 02 section 1 |
| Planner picks named profiles, never raw flags | 04 section 2, 05 section 2 |
| Only zapActiveScan is held in P0, so the approval gate is demonstrable | 05 section 2 |
| Human only approval route with a startup token, kept in memory | 06 section 5 |
| No login, local only, CORS limited to the local frontend | 06 section 4, 03 section 2 |
| Feature wise folders for backend and frontend, one way dependencies | 12 section 2, 14 section 2 |
| Next.js as a client side shell, all logic in FastAPI | 03, 14 section 1 |
| Thin P0 gate by end of 4 Nov, fallback midday 5 Nov, cut order | 12 section 1 |
| Gateway code rewritten after the event start, disclosed in the README | 07, 11 section 5 |
| REPLAY output always labelled, recordings kept out of git | 04 section 5, 10 section 5 |
| Evidence checker is deterministic and overrides any agent | 04 section 3 |

## 3. Open items

Ask the organizers on Discord. Record answers in the PRD, section 10.

1. Is prior code allowed.
2. May lab scan output go to external LLM APIs.
3. When is the lab target released.
4. Is there a live evaluation round.
5. Does Nikto count as an active scan.

Verify on day one. The full list is in 03 section 5 and 05 section 8.

1. Versions, free tier limits and licences.
2. Real Nmap, ZAP and Nikto output saved as fixtures.
3. ZAP API calls and alert confidence values.
4. WeasyPrint rendering inside the backend container.
5. Next.js version and its page params behavior.

Still undecided.

1. Grok (xAI) or Groq for the second model family.
2. Laptop OS and RAM.
3. Plain CSS variables or shadcn. Recommendation: plain CSS.
4. Search GitHub and Google for "Warrant pentest" and "Warrant security scanner" before creating more repo content.

## 4. Review log, 2 Nov 2026

Checked across all fifteen documents.

1. Every cross reference by section number was compared against the actual headings. All resolve.
2. Prose scanned for dashes, hyphenated words and underscores outside code. Clean.
3. Searched for stale terms (Vite, React Router, eleven). Fixed.
4. Contrast ratios for the design tokens were computed. Control borders failed, so a stronger token was added. Three tinted badge pairs pass by a thin margin and are flagged.
5. Plan hours re added: 45 hours across Phases 1 to 7, not 44. Assumptions now stated.
6. Fixed a dependency cycle between runs and approvals.
7. Removed a session token that nothing issued and that contradicted the no login decision. Human token handling made consistent as memory only.
8. Added the Nikto question to the PRD.
9. Added load, scale, trade off and revisit sections to the Architecture document.
10. Added tint tokens, CSS variable naming, a component reference, patterns and an audit checklist to design.md.

Not checked, because it cannot be checked from here: any tool command, endpoint, version number, licence, free tier limit or output format. All of those stay UNVERIFIED until day one.

---

## 5. Acknowledgements

Third party resources. Disclosed under hackathon rule 4.5. Licences were read on 2 Nov 2026 from the licence files in each repository.

| Name | Source | Licence |
|---|---|---|
| UI UX Pro Max (agent skill, frontend craft only) | github.com/nextlevelbuilder/ui-ux-pro-max-skill | MIT |
| Impeccable (agent skill, frontend craft only) | github.com/pbakaus/impeccable | Apache 2.0 |

Both are used only for accessibility, contrast, spacing, keyboard use, focus handling and screen review inside the design tokens of docs/13-design.md. They do not define this project's design system. See docs/03-tech-stack.md section 7 for the use restrictions.

Disclosure. The gateway design (scope, gateway, approvals, audit) derives from an earlier personal project, TETHER, and is being reimplemented fresh during the event. The planning documents in docs/ were written with AI assistance and are disclosed under rules 5.2 to 5.4.
