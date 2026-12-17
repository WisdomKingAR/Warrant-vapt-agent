import React from "react";
import type { Finding } from "./types";

const ORDER = ["critical", "high", "medium", "low", "info"];

/** One stacked bar of the listed findings. The counts are written out, so colour is not the only cue. */
export function SeverityBar({ findings }: { findings: Finding[] }) {
  const counts = ORDER.map(s => ({ severity: s, count: findings.filter(f => f.severity === s).length }));
  return (
    <div>
      <div className="sev-bar" aria-hidden="true">
        {counts.filter(c => c.count > 0).map(c => (
          <i key={c.severity} style={{ flex: c.count, background: `var(--color-sev-${c.severity})` }} />
        ))}
      </div>
      <ul className="sev-legend" aria-label="Findings by severity">
        {counts.map(c => (
          <li key={c.severity} style={{ "--swatch": `var(--color-sev-${c.severity})` } as React.CSSProperties}>
            {c.count} {c.severity}
          </li>
        ))}
      </ul>
    </div>
  );
}
