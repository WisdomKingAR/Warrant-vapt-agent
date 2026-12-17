"use client";
import React, { useEffect, useState } from "react";
import { errorMessage } from "@/shared/api/client";
import { Button } from "@/shared/ui/Button";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Banner } from "@/shared/ui/Banner";
import { getAudit, verifyAudit } from "./api";
import type { AuditEntry } from "./types";

// Plain words for the event names the backend records.
const EVENTS: Record<string, string> = {
  scopeRegistered: "Target saved",
  runStarted: "Scan started",
  gateDecision: "Safety check on a step",
  actionStarted: "Step started",
  actionFinished: "Step finished",
  actionFailed: "Step failed",
  approvalRequested: "Permission requested",
  approvalDecided: "Permission decided, with a reason",
  approvedActionStarted: "Allowed step started",
  runStopped: "Scan ended",
  findingOutOfScope: "Result outside your target, left out",
  findingPatched: "Finding updated",
  findingStoreError: "A finding could not be saved",
  plannerError: "The planner failed",
};

export function AuditLog({ runId }: { runId: string | null }) {
  const [onlyRun, setOnlyRun] = useState(false);
  const filter = onlyRun && runId ? runId : "";
  const [result, setResult] = useState<{ filter: string; entries: AuditEntry[]; error: string | null } | null>(null);
  const [verify, setVerify] = useState<{ valid: boolean; firstBrokenSeq?: number } | null>(null);
  const [verifyError, setVerifyError] = useState<string | null>(null);
  const [verifying, setVerifying] = useState(false);

  useEffect(() => {
    let active = true;
    getAudit(filter || undefined)
      .then(r => { if (active) setResult({ filter, entries: r.entries, error: null }); })
      .catch(e => { if (active) setResult({ filter, entries: [], error: `Could not load the audit log. ${errorMessage(e)}` }); });
    return () => { active = false; };
  }, [filter]);

  async function runVerify() {
    setVerifying(true);
    try { setVerify(await verifyAudit()); setVerifyError(null); }
    catch (e) { setVerify(null); setVerifyError(`Could not verify the audit chain. ${errorMessage(e)}`); }
    finally { setVerifying(false); }
  }

  const current = result?.filter === filter ? result : null;

  return (
    <section className="box" aria-labelledby="audit-heading">
      <div className="pad form-stack">
        <h2 id="audit-heading">What happened</h2>
        <div className="action-row">
          <Button variant="secondary" size="sm" loading={verifying} onClick={runVerify}>Verify chain</Button>
          {runId && (
            <label className="choice">
              <input type="checkbox" checked={onlyRun} onChange={e => setOnlyRun(e.target.checked)} />
              Show only this run
            </label>
          )}
          {verify && (
            <strong role="status" style={{ color: verify.valid ? "var(--color-ok)" : "var(--color-bad)" }}>
              {verify.valid ? "Chain valid" : `First broken: seq ${verify.firstBrokenSeq}`}
            </strong>
          )}
        </div>
        {verifyError && <div role="alert"><Banner variant="error" message={verifyError} /></div>}
        {current?.error && <div role="alert"><Banner variant="error" message={current.error} /></div>}
      </div>
      {!current ? <EmptyState message="Loading audit log" />
        : current.entries.length === 0 ? <EmptyState message={current.error ? "Audit log unavailable" : "No audit entries"} />
        : (
          <ol>
            {current.entries.map(e => (
              <li key={e.seq} className={e.event === "approvalDecided" ? "audit-row decision" : "audit-row"}>
                <span className="muted">{e.seq}</span>
                <span>{EVENTS[e.event] ?? e.event}<span className="muted small"> by {e.actor}</span></span>
                <code className="muted">{e.entryHash?.slice(0, 8)}</code>
              </li>
            ))}
          </ol>
        )}
    </section>
  );
}
