"use client";
import React, { useState } from "react";
import Link from "next/link";
import { InlineApproval } from "@/features/approvals";
import { errorMessage } from "@/shared/api/client";
import { Banner } from "@/shared/ui/Banner";
import { Button } from "@/shared/ui/Button";
import { EmptyState } from "@/shared/ui/EmptyState";
import { postStop } from "./api";
import { PlanStepCard } from "./PlanStepCard";
import { loopFailure } from "./startDemoRun";
import type { Run } from "./types";
import { stopText } from "./words";

const row = { display: "flex", gap: "var(--space-3)", alignItems: "center", flexWrap: "wrap", margin: "var(--space-4) 0" } as const;
const primaryLink = { background: "var(--color-accent)", color: "var(--color-accent-text)" } as const;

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

  return (
    <div>
      <div style={row}>
        <p role="status"><strong>{working ? "Working" : held ? "Paused for your decision" : "Finished"}</strong></p>
        {active && <Button variant="danger" size="sm" onClick={stop}>Stop</Button>}
        <span style={{ color: "var(--color-text-muted)", fontSize: "var(--font-size-sm)" }}>Run {run.runId}</span>
      </div>
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}
      {failure && <div role="alert"><Banner variant="error" message={`The request that drives this run failed. ${failure}`} /></div>}
      {held && <Banner variant="held" message="This run is paused. One step needs your decision." />}
      {!active && run.stopReason && <p>{stopText(run.stopReason)}</p>}
      {run.stopDetail && <Banner variant="error" message={`Details: ${run.stopDetail}`} />}
      {run.actions.length === 0 ? (
        <EmptyState message={working ? "Waiting for the first step" : "No steps to show"}
          detail={working ? "This page updates by itself." : "No scan steps were recorded for this run."} />
      ) : (
        <ol style={{ listStyle: "none" }}>
          {run.actions.map((a, i) => <PlanStepCard key={a.actionId} action={a} step={i + 1} />)}
        </ol>
      )}
      {run.status !== "stopped" && (held || approvalOpen) && <InlineApproval key={heldId} runId={run.runId} onDone={() => void approvalDone()} />}
      {!active && (
        <div style={row}>
          <Link href="/findings" className="button-link" style={primaryLink}>See findings</Link>
          <Button variant="secondary" onClick={onReset}>Start another scan</Button>
        </div>
      )}
    </div>
  );
}
