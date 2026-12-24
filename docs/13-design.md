# Warrant design.md

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Label key: VERIFIED, UNVERIFIED, DECISION. Copy this file to the repo root as DESIGN.md if your coding tool looks for that name.

Implementation status: nothing is built. This file is the visual contract. It builds on docs/09-ui-spec.md, which defines screens and behavior. This file defines how things look.

---

## 1. Direction

DECISION. A plain, professional, mostly white interface for an analyst who is reading evidence. It is a custom minimal system, closest in spirit to the Swiss typographic style in your design files: hairline rules, no shadows, restrained colour, strong type hierarchy. It does not use any of the eight style files directly.

The tone of the interface is calm and exact. Nothing is decorative. Colour carries meaning only for severity, status and gate decisions, and always with a text label.

## 2. Tokens

All hex values are DECISION drafts. Contrast ratios were computed with the WCAG relative luminance formula during the 1 Nov review and are listed in section 2.5. They still need a look on a real screen and a projector. Target is WCAG AA.

### 2.1 Colour

| Token | Value | Use |
|---|---|---|
| bg | #FFFFFF | Page background |
| surface | #F6F7F9 | Cards, code blocks |
| border | #D9DDE3 | Hairline borders |
| text | #111827 | Primary text |
| textMuted | #4B5563 | Secondary text |
| accent | #1D4ED8 | Links, primary button, focus ring |
| accentText | #FFFFFF | Text on accent |
| sevInfo | #4B5563 | Severity info |
| sevLow | #1D4ED8 | Severity low |
| sevMedium | #B45309 | Severity medium |
| sevHigh | #C2410C | Severity high |
| sevCritical | #B91C1C | Severity critical |
| ok | #15803D | Allowed, confirmed |
| warn | #B45309 | Held, suspected |
| bad | #B91C1C | Denied, rejected, failure |
| modeLive | #15803D | LIVE badge |
| modeReplay | #B45309 | REPLAY badge |
| modeImport | #1D4ED8 | IMPORT badge |

Badge and banner backgrounds use these tint tokens, with the full strength colour as text and border.

| Token | Value | Pairs with |
|---|---|---|
| infoBg | #F3F4F6 | sevInfo |
| accentBg | #DBEAFE | accent, sevLow, modeImport |
| okBg | #DCFCE7 | ok, modeLive |
| warnBg | #FEF3C7 | warn, sevMedium, modeReplay |
| orangeBg | #FFEDD5 | sevHigh |
| badBg | #FEE2E2 | bad, sevCritical |
| borderStrong | #6B7280 | Borders of inputs, buttons and other controls, which need 3:1 against the page |
| scrim | rgba(17, 24, 39, 0.4) | Reserved, no overlay is used now |

The plain border token is for decorative hairlines between rows and cards only. It is too light to mark the edge of a control.

### 2.2 Type

| Token | Value |
|---|---|
| fontSans | system sans serif stack |
| fontMono | system monospace stack, used for evidence, ids, hashes, commands |
| sizeSm | 13px |
| sizeBase | 16px |
| sizeLg | 18px |
| sizeXl | 24px |
| size2xl | 32px |
| weightRegular | 400 |
| weightMedium | 500 |
| weightBold | 700 |
| lineHeight | 1.5 for text, 1.3 for headings |

### 2.3 Space, radius, line

Spacing scale in 4px steps: 4, 8, 12, 16, 24, 32, 48. Component padding 12 or 16. Section gaps 24 or 32. Radius 4px everywhere, 0 for tables. Borders are 1px. No box shadows. Focus ring is a 2px accent outline with 2px offset.

### 2.4 Motion

None, apart from a short opacity change on hover and focus (under 150 ms). No page transitions, no animated charts. Respect reduced motion.

### 2.5 Contrast check

Computed on 1 Nov with the WCAG relative luminance formula. Text needs 4.5 to 1, control borders and the focus ring need 3 to 1.

| Pair | Ratio | Result |
|---|---|---|
| text on bg | 17.74 | Pass |
| text on surface | 16.55 | Pass |
| textMuted on bg | 7.56 | Pass |
| textMuted on surface | 7.05 | Pass |
| accent on bg | 6.70 | Pass |
| accentText on accent | 6.70 | Pass |
| sevMedium, warn, ok on bg | 5.02 | Pass |
| sevHigh on bg | 5.18 | Pass |
| sevCritical, bad on bg | 6.47 | Pass |
| warn on warnBg | 4.51 | Pass, thin margin |
| sevHigh on orangeBg | 4.52 | Pass, thin margin |
| ok on okBg | 4.57 | Pass, thin margin |
| borderStrong on bg | 4.83 | Pass for controls |
| border on bg | 1.36 | Fails for controls. Decorative hairlines only |

The three tinted badge pairs pass by a hair. Do not lighten those text colours or darken those tint backgrounds. Badge text is small, so the 4.5 requirement applies.

### 2.6 CSS variable naming

Every token above becomes a CSS variable by prefixing its category and converting to kebab case.

1. Colours: `--color-bg`, `--color-surface`, `--color-border`, `--color-border-strong`, `--color-text`, `--color-text-muted`, `--color-accent`, `--color-accent-bg`, `--color-sev-critical`, `--color-mode-live` and so on.
2. Space: `--space-1` to `--space-7` for 4, 8, 12, 16, 24, 32, 48 pixels.
3. Type: `--font-sans`, `--font-mono`, `--font-size-sm`, `--font-size-base`, `--font-size-lg`, `--font-size-xl`, `--font-size-2xl`.
4. Shape: `--radius`, `--border-width`, `--focus-ring`.
5. Components use variables only. No hex values and no pixel values outside the scale inside component files. Tokens live in one file, `shared/styles/tokens.css`.

### 2.7 Elevation

None. Hierarchy comes from borders, surface fill and type weight, never shadows. Nothing floats above the page.

## 3. Layout

DECISION, 17 Dec 2026, direction B.

1. A side rail, 248px, filled with the text colour. It holds the product name, the four numbered steps and, at the bottom, the allowed target, its tools and the mode badge of the current run. Under 860px the rail becomes a band across the top.
2. Content width up to 1120px with 48px padding, 16px on narrow screens.
3. Two column layouts collapse to one column under 1100px. The demo runs on a laptop, so mobile layouts are not a priority, but nothing may overflow horizontally.
4. Lists are full width inside their column.

## 4. Components

| Component | Anatomy and rules |
|---|---|
| Button | Primary: accent fill, white text. Secondary: white fill, border, text colour. Danger: white fill, bad colour text and border. Height 36px, padding 12px 16px. States: default, hover (slightly darker), focus (ring), disabled (reduced contrast, not clickable), loading (label stays, small spinner, disabled) |
| Input and textarea | White, 1px border, radius 4, label above, helper text below, error text in bad colour with an icon and words. Focus border accent plus ring |
| Select | Same as input |
| Table | Surface header, hairline row separators, no zebra stripes, hover row light surface, clickable rows have a visible focus state. Numeric columns right aligned |
| Badge | Pill free, radius 4, 12px text, uppercase for mode and gate, sentence case for status. Always text |
| Card | Surface or white fill, 1px border, padding 16. No shadow |
| Evidence panel | Sits beside the findings list, below it on narrow screens. Holds the evidence view |
| Document | 2px text colour border with a title bar filled in the text colour. Used for the permission request, the demo plan, the allowed summary and the report box |
| Banner | Full width strip inside the content column. Variants: info, held, error, disconnected. Text plus a link or action |
| Code block | Monospace, surface fill, border, horizontal scroll, copy button. Used for evidence excerpts |
| Bar chart | One simple chart, severity distribution. Hand drawn SVG bars with text labels and counts, no chart library |
| Empty state | One sentence and one action |
| Spinner | Small, used only inside buttons and next to running steps |
| Audit entry row | Sequence, time, actor, event, hash prefix in mono |

### 4.1 Component reference

Props are drafts for the React components in `shared/ui`. All states listed must exist before a component is called done.

**Button**

| Item | Detail |
|---|---|
| Use when | Any action. One primary button per screen area |
| Props | variant (primary, secondary, danger), size (md, sm), loading (boolean), disabled (boolean), onClick, children |
| Variants | Primary for the main action. Secondary for supporting actions. Danger for reject and stop |
| Sizes | md at least 40px high, sm 28px high |
| States | Default, hover, focus (ring), disabled, loading (label stays, small spinner, not clickable) |
| Accessibility | Native button element. Enter and Space activate. Loading sets `aria-busy`. Disabled uses the disabled attribute |

**Input, textarea and select**

| Item | Detail |
|---|---|
| Use when | Scope entry, request text, reason fields |
| Props | label, value, onChange, helperText, errorText, required, disabled |
| States | Default, focus (accent border and ring), error (bad colour text with an icon and words), disabled |
| Accessibility | Label linked by id. Error text linked with `aria-describedby`. Required marked in text, not by colour alone. Border uses borderStrong |

**Badge**

| Item | Detail |
|---|---|
| Use when | Mode, status, gate and severity labels |
| Props | kind (mode, status, gate, severity, origin), value |
| Variants | Colour pairs from section 2.1 |
| States | Static. Never interactive |
| Accessibility | Plain text inside a span. The word is the signal, colour only reinforces it |

**Table**

| Item | Detail |
|---|---|
| Use when | Findings, audit entries, actions |
| Props | columns, rows, onRowClick, sortKey, emptyMessage |
| States | Default, hover row, focused row, selected row, loading (text), empty (EmptyState), error (Banner) |
| Accessibility | Real table, header cells with scope, sortable headers are buttons with `aria-sort`, clickable rows are reachable by keyboard and open on Enter |

**Evidence panel**

| Item | Detail |
|---|---|
| Use when | Evidence detail for one finding |
| Props | findingId |
| States | Loading, loaded, error |
| Accessibility | Labelled complementary region, the list marks the open row with `aria-current` |

**Banner**

| Item | Detail |
|---|---|
| Use when | Global messages: held action, error, disconnected, replay in use |
| Props | variant (info, held, error, disconnected), message, action |
| Accessibility | role status for info and held, role alert for error. Text always states the situation |

**CodeBlock**

| Item | Detail |
|---|---|
| Use when | Evidence excerpts, command summaries, hashes |
| Props | text, label, copyable |
| States | Default, copied (text change), long content scrolls horizontally |
| Accessibility | Focusable when it scrolls, copy button has a text label |

**SideRail**

| Item | Detail |
|---|---|
| Use when | Moving between the four steps |
| Props | steps with label and href, footer |
| States | Default, hover, current step, earlier step marked done, focus with a white ring |
| Accessibility | nav element with a label, current step marked with `aria-current` |

### 4.2 Patterns

1. Forms. Label above, helper text below, errors inline in text, submit button disabled and showing loading while a request runs. No toasts for validation. The reason field in Approvals is required and blocks both buttons while empty.
2. Data display. A findings list with an evidence panel beside it. The first finding is open by default. The panel shows Observation, Evidence and AI inference as headed blocks, in that order.
3. Feedback. Global conditions use a Banner. Field problems use inline text. There are no toasts and no modal dialogs. Confirmation of an approval is inline on the card.
4. Navigation. The side rail only. No breadcrumbs.
5. Status in motion. A running step shows its status word and a small spinner. Nothing else animates.

## 5. Screens

DECISION, 17 Dec 2026. Navigation is four numbered steps (Target, Scan, Findings, Report) after a start screen. The approval card sits inside Scan, so there is no Approvals tab and no held count on a tab.

Behavior is in docs/09-ui-spec.md. Visual notes:

1. Scope. Chat on the left at about 60 percent, scope panel on the right. Out of scope targets show a red DENY label and the reason.
2. Run. Plan steps as a vertical list of cards. Each card has a header line (tool, profile, target), the reason in regular text, basedOn as small links, the gate badge and the status. Mode badges sit in the top right of the page and on each card.
3. Findings. Filters in one row, then the severity bar, then the list with the evidence panel beside it. The panel separates Observation, Evidence and AI inference with headings. AI inference has a left border in the accent colour and the label AI inference.
4. Approvals. A list of cards, one per held action, each with the reason it was held and two buttons with a required reason field. Largest buttons on the page, since this is the point of the demo.
5. Report. Left: report preview. Right: audit trail with a verify button and a result line.

## 6. Voice and microcopy

1. Plain sentences. No exclamation marks, no emoji, no marketing words.
2. Say what happened and what the analyst can do next.
3. Use the same words as the documents: scope, plan, held, approved, denied, observation, evidence, AI inference, suspected, confirmed.
4. Errors state the cause in one sentence and include the request id.
5. Never show a fallback as live. Mode badges are always visible.
6. Examples:
   1. Denied: "Target 10.1.2.3 is outside the registered scope. No scan was started."
   2. Held: "This action sends attack payloads. It needs your approval before it runs."
   3. Empty findings: "No findings yet. Start a run from the Scope tab."
   4. Rejected finding: "Rejected. The cited excerpt was not found in the stored raw output."

## 7. Accessibility

1. Contrast meets AA for text and the focus ring, and 3 to 1 for control borders. Computed values are in section 2.5. Recheck on a real screen and a projector.
2. Keyboard reaches everything. Visible focus on every control.
3. Colour is never the only signal. Every colour has a label.
4. Tables use real header cells. The findings list is reachable by keyboard.
5. Live updates are announced with a polite live region, with a cap so it does not spam.
6. No hover only information.

## 8. Do and do not

Do:

1. Use only tokens from section 2.
2. Keep the five screens plain and consistent.
3. Show evidence as verbatim text in mono.
4. Keep the approval controls inside the approvals feature only.

Do not:

1. Add gradients, shadows, animation, illustrations, 3D or landing page effects.
2. Use colour alone for meaning.
3. Add a UI kit or chart library without adding it to docs/03-tech-stack.md first.
4. Place approve or reject controls anywhere else.
5. Display a score or id the backend did not send.

### 8.1 Audit checklist for day six

Run this against the finished UI, using the design system audit format. Fill the scorecard from what you find.

1. Search all component and feature styles for hex values. Expected: zero outside tokens.css.
2. Search for spacing or size values outside the scale. Expected: zero.
3. Search for font families other than the two tokens. Expected: zero.
4. Check every shared component has every state listed in section 4.1.
5. Check names match this file: Button, Input, Badge, Banner, CodeBlock, SideRail.
6. Check every use of colour has a text label beside it.
7. Tab through every screen. Focus must be visible and in a sensible order.
8. Turn on reduced motion in the operating system. Nothing may animate.
9. Recheck contrast on the real screen and projector.

| Component | States complete | Variants complete | Documented here | Score out of 10 |
|---|---|---|---|---|
| Button | | | | |
| Input | | | | |
| Badge | | | | |
| Table | | | | |
| Banner | | | | |
| CodeBlock | | | | |
| SideRail | | | | |

## 9. Frontend session block

Paste at the top of every frontend coding session, together with the block in docs/14-frontend-guidelines.md section 9.

```
WARRANT DESIGN RULES
Plain white professional interface. Use only the tokens in docs/13-design.md section 2.
No shadows, gradients, animation, illustrations or chart libraries.
Colour only for severity, status, gate and mode, always with a text label.
Evidence is verbatim monospace text. AI inference is visibly separate and labelled.
Mode badges (LIVE, IMPORT, REPLAY) are always visible.
Approve and reject controls exist only in the approvals feature, shown inside the Scan step beside the held action.
Radius 4px, borders 1px, spacing in 4px steps. Control borders use borderStrong.
Colours come from CSS variables in tokens.css, never hex values in components.
Visible focus on every control.
Every screen handles loading, empty, error, held and disconnected states.
```

## 10. Not implemented

No component or screen exists yet. Hex values and sizes are drafts to be tuned on a real screen.
