// Warrant shared Badge component — tokens only, no hex values, no interaction
import React from "react";

type BadgeKind = "mode" | "status" | "gate" | "severity";

interface BadgeProps {
  kind: BadgeKind;
  value: string;
}

interface BadgeStyle {
  color: string;
  borderColor: string;
  background: string;
}

function resolveStyle(kind: BadgeKind, value: string): BadgeStyle {
  const v = value.toLowerCase();

  if (kind === "mode") {
    if (v === "live")   return { color: "var(--color-mode-live)",   borderColor: "var(--color-mode-live)",   background: "var(--color-ok-bg)" };
    if (v === "replay") return { color: "var(--color-mode-replay)", borderColor: "var(--color-mode-replay)", background: "var(--color-warn-bg)" };
    // import / default
    return { color: "var(--color-mode-import)", borderColor: "var(--color-mode-import)", background: "var(--color-accent-bg)" };
  }

  if (kind === "severity") {
    if (v === "low")      return { color: "var(--color-sev-low)",      borderColor: "var(--color-sev-low)",      background: "var(--color-accent-bg)" };
    if (v === "medium")   return { color: "var(--color-sev-medium)",   borderColor: "var(--color-sev-medium)",   background: "var(--color-warn-bg)" };
    if (v === "high")     return { color: "var(--color-sev-high)",     borderColor: "var(--color-sev-high)",     background: "var(--color-orange-bg)" };
    if (v === "critical") return { color: "var(--color-sev-critical)", borderColor: "var(--color-sev-critical)", background: "var(--color-bad-bg)" };
    // info / default
    return { color: "var(--color-sev-info)", borderColor: "var(--color-sev-info)", background: "var(--color-info-bg)" };
  }

  if (kind === "gate") {
    if (v === "allow" || v === "runs") return { color: "var(--color-ok)",   borderColor: "var(--color-ok)",   background: "var(--color-ok-bg)" };
    if (v === "deny")  return { color: "var(--color-bad)",  borderColor: "var(--color-bad)",  background: "var(--color-bad-bg)" };
    // hold
    return { color: "var(--color-warn)", borderColor: "var(--color-warn)", background: "var(--color-warn-bg)" };
  }

  // kind === "status"
  if (v === "confirmed") return { color: "var(--color-ok)",   borderColor: "var(--color-ok)",   background: "var(--color-ok-bg)" };
  if (v === "rejected")  return { color: "var(--color-bad)",  borderColor: "var(--color-bad)",  background: "var(--color-bad-bg)" };
  // suspected
  return { color: "var(--color-warn)", borderColor: "var(--color-warn)", background: "var(--color-warn-bg)" };
}

export function Badge({ kind, value }: BadgeProps) {
  const { color, borderColor, background } = resolveStyle(kind, value);

  const style: React.CSSProperties = {
    display: "inline-block",
    padding: "var(--space-1) var(--space-2)",
    fontSize: "var(--font-size-sm)",
    fontWeight: 600,
    fontFamily: "var(--font-sans)",
    letterSpacing: "0.02em",
    border: "var(--border-width) solid",
    borderRadius: "var(--radius)",
    color,
    borderColor,
    background,
    textTransform: "uppercase",
    lineHeight: 1.3,
    userSelect: "none",
    whiteSpace: "nowrap",
  };

  return <span style={style}>{value}</span>;
}
