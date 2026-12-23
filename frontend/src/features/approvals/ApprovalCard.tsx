"use client";
import React from "react";
import { Button } from "@/shared/ui/Button";
import type { Approval } from "./types";

// Only active scans are held: what each one is and what it sends.
const ACTIVE: Record<string, { step: string; sends: string }> = {
  niktoDefault: { step: "Web server check with Nikto", sends: "Thousands of requests for files and settings" },
  zapActiveScan: { step: "Active web scan with ZAP", sends: "Test attacks against the website" },
  nucleiScan: { step: "Known problem checks with Nuclei", sends: "Thousands of probing requests to the website" },
};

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
          <dt>Step</dt><dd>{ACTIVE[approval.profile]?.step ?? `Run ${approval.tool}`}</dd>
          <dt>Address</dt><dd><code>{approval.target}</code></dd>
          {ACTIVE[approval.profile] && <><dt>What it sends</dt><dd>{ACTIVE[approval.profile].sends}</dd></>}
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
