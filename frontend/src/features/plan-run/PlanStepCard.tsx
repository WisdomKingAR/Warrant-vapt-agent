"use client";
import React from "react";
import { Badge } from "@/shared/ui/Badge";
import { Spinner } from "@/shared/ui/Spinner";
import type { Action } from "./types";

export function PlanStepCard({ action }: { action: Action }) {
  return (
    <div style={{ border: "1px solid var(--color-border)", borderRadius: "var(--radius)", padding: "var(--space-4)", marginBottom: "var(--space-3)", background: "var(--color-surface)" }}>
      <div style={{ display: "flex", gap: "var(--space-3)", alignItems: "center", marginBottom: "var(--space-2)" }}>
        <strong>{action.tool}</strong>
        <span style={{ color: "var(--color-text-muted)" }}>{action.profile}</span>
        <code style={{ fontFamily: "var(--font-mono)", fontSize: "var(--font-size-sm)" }}>{action.target}</code>
        <Badge kind="gate" value={action.gateDecision} />
        <Badge kind="status" value={action.status} />
        {action.status === "running" && <Spinner />}
      </div>
      {action.error && <p style={{ color: "var(--color-bad)", fontSize: "var(--font-size-sm)" }}>{action.error}</p>}
    </div>
  );
}

