# Warrant Report Spec

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Label key: VERIFIED, UNVERIFIED, DECISION.

Implementation status: no report template or renderer exists.

---

## 1. Goal

VERIFIED (problem statement). The PDF is a client ready VAPT report with an executive view and a technical view. DECISION. It is generated from stored findings, evidence, the audit trail and the tool execution log. No model writes a number, a CVE id or an evidence excerpt into it.

Rendering: Jinja2 templates to HTML and CSS, rendered to PDF by WeasyPrint. Plain white, black text, one accent colour, tables that do not split badly across pages.

## 2. Section template

The six required sections come from the problem statement. Order is fixed.

| # | Section | Contents | Source data |
|---|---|---|---|
| 1 | Executive summary and scope | Plain language outcome, counts by severity and status, top priority findings, approved targets and exclusions, assessment window | scopes, runs, findings |
| 2 | Methodology and execution | Rules of engagement, standards referenced (NIST SP 800 115, OWASP Top 10, CVE, CVSS, CWE, MITRE ATT&CK, NIST CSF 2.0, referenced and not claimed as compliance), assets tested with asset impact, tool execution summary table | scopes, actions |
| 3 | Severity distribution and prioritized findings | Severity chart, ranked table with id, title, asset, severity, priority score, status | findings |
| 4 | Detailed findings | One block per finding, format in section 4 | findings, evidence |
| 5 | Impact and remediation | Impact statement, remediation steps, references, taken from tool output where available | findings |
| 6 | Limitations | Testing limits, assumptions, scan failures and timeouts, imports versus live runs, rejected finding count, analyst overrides, human approvals with timestamps, assessment timestamps | actions, approvals, audit |

DECISION, 23 Dec 2026. When a model answers, section 1 carries its summary and section 5 its fix advice per finding, each labelled AI written with the model name. Finding ids that were not sent and CVE ids not in the scan results are removed. Without a model the report says so and is otherwise complete. A REPLAY run sends nothing to a model unless a recorded answer exists.

Tool execution summary columns: tool, profile, mode (LIVE, IMPORT, REPLAY), start, duration, status, failure note.

## 3. Disclaimer text

Draft. Placed on the cover and in section 2.

> This report lists technical observations from automated tools and AI assisted analysis of their output. Severity, CVSS and CVE data come from the tools or from public vulnerability data. Framework references (OWASP, MITRE ATT&CK, NIST CSF) are heuristic mappings and do not state compliance with any framework. Findings marked suspected have not been independently confirmed. Testing was limited to the authorized scope listed in this report.

## 4. Finding block format

Every finding shows:

1. Header line: finding id, title, severity badge, priority score, status badge (confirmed or suspected).
2. Asset: host, port, protocol, URL and parameter where present.
3. Sources: each tool, rule id, and mode. A merged finding lists all sources.
4. CVE, CWE and CVSS with the origin of each (tool, NVD or AI estimated). Omit a row if there is no value. Never show an empty placeholder as if it were data.
5. Observation: what the tool output directly shows. Plain text, labelled Observation.
6. Evidence: excerpt in a monospace block, with evidence id, source tool, run id, raw reference and sha256 prefix.
7. AI inference: labelled AI inference, with the model name. Shown in a visually distinct style. Omitted if none.
8. Validation: status history, any approval id and outcome.
9. Impact and remediation, with references.
10. Standards mapping line, labelled heuristic.

Observation and AI inference are never merged into one paragraph.

## 5. Evidence references

1. Every excerpt carries the evidence id and a raw reference so a reader can find the line in the stored raw output.
2. The report appendix lists raw output files per run with sha256 values.
3. The UI shows the same reference, so a judge can trace one finding to its source evidence live.

## 6. Worked example

This block shows format only. Angle bracket values are placeholders. It is not tool output and must not be copied into any demo.

```
F-<number>  <title from tool rule name>
Severity: <severity>   Priority: <score>   Status: <suspected or confirmed>
Asset: <host>:<port>/<protocol>  URL: <url>  Parameter: <parameter>
Sources: <tool> rule <ruleId> (<LIVE or IMPORT or REPLAY>); <second tool if merged>
CWE: <id from tool>   CVE: <id present in raw output, else row omitted>   CVSS: <score> (origin: <tool or nvd>)

Observation
<one or two sentences restating what the tool reported>

Evidence
E-<number> from <tool>, run <runId>, raw reference <file and offset>, sha256 <first 12 characters>
<verbatim excerpt from the raw output>

AI inference (<model name>)
<what the model concluded, clearly marked as inference>

Validation
<history of status changes, approval id and outcome if any>

Impact and remediation
<from tool output and cited references>

Standards (heuristic)
OWASP: <category>   ATT&CK: <technique>   CSF 2.0: <subcategory>
```

## 7. Rules for generation

1. Rejected findings are excluded from sections 3 to 5 and counted in section 6.
2. Fields without data are omitted, not filled.
3. Dates are shown in IST with the UTC value in the appendix.
4. A report built from REPLAY data says so on the cover and in section 2.
5. If the audit chain failed verification, the cover says so.
6. A sample report generated from practice targets is the required sample deliverable. It is labelled as generated against practice targets.

## 8. Not implemented

Template, renderer, severity chart and sample report are all unbuilt.

## Changes on 23 Dec 2026

1. Findings are listed worst first. Rejected findings are listed apart with the reason and counted nowhere.
2. The report lists every step with its result and, for active checks, who approved it, when and why.
3. Coverage warnings appear for steps that did not finish and for a target that stopped answering during a step.
4. A Nikto file finding is rejected when the site returns the same page for a made up address.
5. Rules listed in `features/findings/overlaps.py` become one finding with every source: wildcard CORS, missing content security policy, missing strict transport security, the recruiting header and robots.txt. Anything not listed stays separate. Evidence from the later tool is checked before it is added.
