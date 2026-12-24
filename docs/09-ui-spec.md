# Warrant UI Spec

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Label key: VERIFIED, UNVERIFIED, DECISION.

Implementation status: no screen is built.

---

## 1. Principles

1. DECISION. Plain white, professional, readable under a projector. No 3D, no animation heavy landing page, no decorative charts.
2. One job per screen. Five screens, one top navigation bar.
3. Honesty in the interface. Every run shows LIVE, IMPORT or REPLAY. Every finding shows confirmed or suspected. Observation and AI inference are visibly separate.
4. The human approval control exists only on the Approvals screen.
5. Analysis over data. Show the severity distribution and the reason for each plan step, not walls of rows.
6. Time budget. UI work is capped so it does not eat the core logic days.

## 2. Screens

DECISION, 17 Dec 2026, replaces the five tab layout below where they differ. A start screen explains the product and offers the scripted demo or your own lab target. A side rail shows four numbered steps (1 Target, 2 Scan, 3 Findings, 4 Report) with the allowed target and mode badge below them. Findings are a list with an evidence panel beside it, replacing the table and drawer described below. A held action is approved or rejected inside the Scan step. The /approvals route redirects to Scan. The human token is still required and held in memory only.

### 2.1 Chat and scope

Purpose: take the analyst request and register scope.

1. Chat input and message history. The agent replies with its understanding and the scope check result.
2. Scope panel: targets, CIDR ranges, hostnames, exclusions, asset impact per target, allowed tools.
3. Scope summary card with a clear in scope and out of scope result for each entered target.
4. A start run button, disabled until scope is valid.
5. Warning when a target resolves to a public address.

### 2.2 Plan and run

Purpose: show what the agent plans, why, and how it is going.

1. Plan list: each step shows tool, target, profile, rationale, basedOn links, expected evidence and gate decision (ALLOW, DENY, HOLD) with the reason.
2. Live tool status per step: queued, running, done, failed, timedOut, held, denied, with duration.
3. LIVE or REPLAY or IMPORT badge on every run, and a model call badge showing LIVE or REPLAY.
4. Failures and retries shown inline with a plain error summary.
5. Stop button for the analyst.
6. Stop reason when the run ends.

### 2.3 Findings

Purpose: review, trace and triage.

1. Table sorted by priority. Columns: id, title, asset, severity, priority, status, sources, mode.
2. Filters: severity, status, tool, asset.
3. Severity distribution chart above the table. A simple bar chart is enough.
4. Evidence drawer opens from a row. It shows observation, evidence excerpt, source tool, run id, raw reference, sha256, CVE and CWE with origin, and AI inference in a distinct style.
5. Merged findings show every source and every affected asset.
6. Analyst controls for severity or status override, with a required reason. Overrides are logged.
7. Rejected findings are hidden by default with a toggle, each showing its rejection reason.

### 2.4 Approvals

Purpose: the human decision point.

1. Queue of held actions: tool, profile, target, why it was held, which plan step proposed it.
2. Approve and reject buttons with a required reason field. This is the only screen with these controls.
3. Human token entry on first use, held in browser memory only. A page refresh asks for it again.
4. After a decision, the entry shows who decided, when, and the audit entry id.
5. Empty state: no held actions.

### 2.5 Report and audit

Purpose: output and accountability.

1. Report preview and a download PDF button.
2. Cover flags: REPLAY data used, audit chain failed verification.
3. Audit trail viewer: sequence, time, actor, event, short payload summary, hash prefix.
4. Verify button. Result shows valid, or the first broken sequence number.
5. Integration matrix table showing each of the seven tools plus Nuclei as Live, Import only, Planned or Unsupported.

## 3. States for every screen

| State | Behavior |
|---|---|
| Loading | Plain text or small spinner, no layout jump |
| Empty | One sentence on what to do next |
| Error | Plain message from the API error format, with the request id, no stack traces |
| Held | Clear banner with a link to the Approvals screen |
| Disconnected | Banner when the WebSocket drops, with automatic retry |

## 4. Badges

| Badge | Values | Meaning |
|---|---|---|
| Mode | LIVE, IMPORT, REPLAY | Where the data or model output came from |
| Status | suspected, confirmed, rejected | Finding validation state |
| Gate | ALLOW, DENY, HOLD | Gateway decision |
| Origin | tool, nvd, aiEstimated | Source of a score or id. aiEstimated is labelled AI estimated |

Badges use text, not colour alone.

## 5. Design tokens

DECISION, draft values. Check contrast on a real screen.

| Token | Draft value |
|---|---|
| Background | white |
| Surface | very light grey |
| Text | near black |
| Muted text | mid grey that still passes contrast on white |
| Border | light grey |
| Accent | one dark blue |
| Severity | info grey, low blue, medium amber, high orange, critical red, always with a text label |
| Font | system sans serif stack, monospace for evidence |
| Spacing | 4 pixel base scale |
| Radius | small, 4 pixels |

## 6. Accessibility basics

1. Text contrast meets WCAG AA. UNVERIFIED until checked with a contrast tool.
2. Every control is reachable by keyboard, with a visible focus outline.
3. Buttons and inputs have text labels. Icons are never the only label.
4. Colour is never the only carrier of severity or status.
5. Tables use proper header cells.
6. Do not rely on hover for essential information, since the demo may run on a touchpad or projector.

## 7. Not implemented

All five screens, the chart, the badges and the audit viewer are unbuilt. Cut order if time runs short: filters first, then the severity chart, then the integration matrix screen section. The Approvals screen and the evidence drawer are not cut.
