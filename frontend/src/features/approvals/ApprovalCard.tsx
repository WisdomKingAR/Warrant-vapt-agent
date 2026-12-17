"use client";
import React from "react";
import { Button } from "@/shared/ui/Button";
import type { Approval } from "./types";

// Only active scans are held today.
const PROFILES: Record<string, string> = { zapActiveScan: "Active web scan with ZAP" };

interface Props {
  approval: Approval;
  reason: string;
  onReason: (r: string) => void;
  busy: boolean;
  onDecide: (decision: "approve" | "reject") => void;
}

export function ApprovalCard({ approval, reason, onReason, busy, onDecide }: Props) {
  const disabled = busy || reason.trim().length === 0;
  return (
    <div className="form-stack" style={{ border: "1px solid var(--color-warn)", borderRadius: "var(--radius)", padding: "var(--space-4)", maxWidth: 560 }}>
      <h2>Do you allow this step?</h2>
      <p><strong>{PROFILES[approval.profile] ?? `Run ${approval.tool}`}</strong> on <code>{approval.target}</code></p>
      <label className="field-label" htmlFor="decision-reason">Your reason (needed for both choices)</label>
      <textarea id="decision-reason" className="text-area" rows={2} maxLength={500} value={reason} onChange={e => onReason(e.target.value)} />
      <div style={{ display: "flex", gap: "var(--space-3)" }}>
        <Button variant="primary" disabled={disabled} onClick={() => onDecide("approve")}>Approve</Button>
        <Button variant="danger" disabled={disabled} onClick={() => onDecide("reject")}>Reject</Button>
      </div>
      {busy && <p role="status">Saving your decision</p>}
    </div>
  );
}
