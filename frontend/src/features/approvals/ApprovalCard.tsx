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
    <div className="doc">
      <h2>Permission requested</h2>
      <div className="doc-body">
        <dl className="facts">
          <dt>Step</dt><dd>{PROFILES[approval.profile] ?? `Run ${approval.tool}`}</dd>
          <dt>Address</dt><dd><code>{approval.target}</code></dd>
          {approval.profile === "zapActiveScan" && <><dt>What it sends</dt><dd>Test attacks against the website</dd></>}
        </dl>
        <label className="field-label" htmlFor="decision-reason">Your reason (needed for both choices)</label>
        <textarea id="decision-reason" className="text-area" rows={2} maxLength={500} value={reason} onChange={e => onReason(e.target.value)} />
        <p className="muted small">Saved in the audit log with your choice.</p>
        <div className="action-row">
          <Button variant="primary" disabled={disabled} onClick={() => onDecide("approve")}>Approve this scan</Button>
          <Button variant="danger" disabled={disabled} onClick={() => onDecide("reject")}>Reject</Button>
        </div>
        {busy && <p role="status">Saving your decision</p>}
      </div>
    </div>
  );
}
