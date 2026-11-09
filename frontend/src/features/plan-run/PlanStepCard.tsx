"use client";
import React from "react";
import { Badge } from "@/shared/ui/Badge";
import { Spinner } from "@/shared/ui/Spinner";
import type { Action } from "./types";

const muted = { color: "var(--color-text-muted)", fontSize: "var(--font-size-sm)" } as const;

export function PlanStepCard({ action, step }: { action: Action; step: number }) {
  return (
    <div style={{ border: "1px solid var(--color-border)", borderRadius: "var(--radius)", padding: "var(--space-4)", marginBottom: "var(--space-3)", background: "var(--color-surface)" }}>
      <div style={{ display: "flex", gap: "var(--space-3)", alignItems: "center", flexWrap: "wrap", marginBottom: "var(--space-2)" }}>
        <span style={muted}>Step {step}</span>
        <strong>{action.tool}</strong>
        <span style={{ color: "var(--color-text-muted)" }}>{action.profile}</span>
        <code style={{ fontFamily: "var(--font-mono)", fontSize: "var(--font-size-sm)" }}>{action.target}</code>
        <Badge kind="gate" value={action.gateDecision} />
        <Badge kind="status" value={action.status} />
        {action.status === "running" && <Spinner />}
      </div>
      {action.rationale && <p><strong>Why:</strong> {action.rationale}</p>}
      {action.expectedEvidence && <p style={muted}>Expected evidence: {action.expectedEvidence}</p>}
      {action.gateDecision === "HOLD" && <p style={muted}>Held for approval. Decide on the Approvals tab.</p>}
      {action.gateDecision === "DENY" && action.gateReason && <p style={{ color: "var(--color-bad)", fontSize: "var(--font-size-sm)" }}>Blocked by the gate: {action.gateReason}</p>}
      {action.error && action.gateDecision !== "DENY" && <p style={{ color: "var(--color-bad)", fontSize: "var(--font-size-sm)" }}>{action.error}</p>}
    </div>
  );
}
