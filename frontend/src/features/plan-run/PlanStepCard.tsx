"use client";
import React from "react";
import type { Action } from "./types";
import { blockText, profileText, stepStatusText } from "./words";

const muted = { color: "var(--color-text-muted)", fontSize: "var(--font-size-sm)" } as const;
const bad = { color: "var(--color-bad)", fontSize: "var(--font-size-sm)" } as const;
const card = {
  border: "1px solid var(--color-border)", borderRadius: "var(--radius)", padding: "var(--space-4)",
  marginBottom: "var(--space-3)", background: "var(--color-surface)",
} as const;

export function PlanStepCard({ action, step }: { action: Action; step: number }) {
  const failed = action.status === "failed" || action.status === "timedOut";
  return (
    <li style={card}>
      <p style={muted}>Step {step}</p>
      <p><strong>{profileText(action.profile, action.tool)}</strong> on <code>{action.target}</code></p>
      {action.rationale && <p><strong>Why:</strong> {action.rationale}</p>}
      {action.expectedEvidence && <p style={muted}>Looking for: {action.expectedEvidence}</p>}
      <p style={muted}>{stepStatusText(action.status)}</p>
      {action.gateDecision === "DENY" && action.gateReason && <p style={bad}>Blocked because {blockText(action.gateReason)}.</p>}
      {failed && action.error && <p style={bad}>{action.error}</p>}
    </li>
  );
}
