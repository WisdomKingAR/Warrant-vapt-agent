"use client";
import React, { useState } from "react";
import Link from "next/link";
import { InlineApproval } from "@/features/approvals";
import { errorMessage } from "@/shared/api/client";
import { Badge } from "@/shared/ui/Badge";
import { Banner } from "@/shared/ui/Banner";
import { Button } from "@/shared/ui/Button";
import { EmptyState } from "@/shared/ui/EmptyState";
import { postStop } from "./api";
import { PlanStepCard } from "./PlanStepCard";
import { ProgressBar } from "./ProgressBar";
import { loopFailure } from "./startDemoRun";
import type { Run } from "./types";
import { stopText } from "./words";

interface Props { run: Run; refresh: () => Promise<void>; onReset: () => void; }

export function RunView({ run, refresh, onReset }: Props) {
  const [error, setError] = useState<string | null>(null);
  // The approval box stays open while its resume request runs, even after the run leaves "held".
  const [approvalOpen, setApprovalOpen] = useState(false);
  // A new held step gets a fresh approval box, even if the last one failed.
  const [heldId, setHeldId] = useState("");
  const heldNow = run.actions.find(a => a.status === "held")?.actionId;
  if (heldNow && heldNow !== heldId) setHeldId(heldNow);
  const held = run.status === "held";
  const working = run.status === "running";
  const active = held || working;
  if (held && !approvalOpen) setApprovalOpen(true);
  const failure = working ? loopFailure(run.runId) : null;

  async function stop() {
    try { await postStop(run.runId); await refresh(); }
    catch (e) { setError(errorMessage(e)); }
  }

  async function approvalDone() {
    await refresh();
    setApprovalOpen(false);
  }

  const asking = run.status !== "stopped" && (held || approvalOpen);

  return (
    <div>
      <div className="page-head">
        <div>
          <h1><span role="status">{working ? "Working" : held ? "Waiting for your decision" : "Finished"}</span></h1>
          <p className="muted">
            {held ? "Nothing more runs until you choose." : working ? "This page updates by itself." : run.stopReason ? stopText(run.stopReason) : ""}
          </p>
        </div>
        <div className="action-row">
          <Badge kind="mode" value={run.mode} />
          <span className="muted small">Run {run.runId}</span>
          {active && <Button variant="danger" onClick={stop}>Stop scan</Button>}
          {!active && <Link href="/findings" className="button-link primary">See findings</Link>}
          {!active && <Button variant="secondary" onClick={onReset}>Start another scan</Button>}
        </div>
      </div>
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}
      {failure && <div role="alert"><Banner variant="error" message={`The request that drives this run failed. ${failure}`} /></div>}
      {run.stopDetail && <Banner variant="error" message={`Details: ${run.stopDetail}`} />}
      <ProgressBar key={run.runId} run={run} />
      <div className={asking ? "cols cols-wide-side" : "narrow"}>
        {run.actions.length === 0 ? (
          <EmptyState message={working ? "Waiting for the first step" : "No steps to show"}
            detail={working ? "This page updates by itself." : "No scan steps were recorded for this run."} />
        ) : (
          <ol className="log">
            {run.actions.map((a, i) => <PlanStepCard key={a.actionId} action={a} step={i + 1} stopped={run.status === "stopped"} />)}
          </ol>
        )}
        {asking && <InlineApproval key={heldId} runId={run.runId} onDone={() => void approvalDone()} />}
      </div>
    </div>
  );
}
