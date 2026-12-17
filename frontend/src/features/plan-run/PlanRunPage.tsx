"use client";
import React, { useState } from "react";
import Link from "next/link";
import { useScope } from "@/app/providers";
import { Badge } from "@/shared/ui/Badge";
import { Banner } from "@/shared/ui/Banner";
import { EmptyState } from "@/shared/ui/EmptyState";
import type { ImportResult } from "./api";
import { ImportSummary } from "./ImportSummary";
import { RunView } from "./RunView";
import { StartForm } from "./StartForm";
import { useCurrentRun } from "./useCurrentRun";

export function PlanRunPage() {
  const { scopeId } = useScope();
  const { runId, setRunId, restored, run, error, refresh } = useCurrentRun();
  const [imported, setImported] = useState<ImportResult | null>(null);
  const summary = imported && imported.runId === runId ? imported : null;
  const target = scopeId.trim();

  function body() {
    if (!restored) return <EmptyState message="Loading" />;
    if (summary) return <ImportSummary result={summary} onReset={() => { setImported(null); setRunId(null); }} />;
    if (runId) {
      return run
        ? <RunView key={run.runId} run={run} refresh={refresh} onReset={() => setRunId(null)} />
        : <EmptyState message="Loading your run" />;
    }
    if (!target) {
      return (
        <div style={{ textAlign: "center" }}>
          <EmptyState message="Choose a target first" detail="A scan only runs against a target you have approved." />
          <Link href="/scope" className="button-link">Choose a target</Link>
        </div>
      );
    }
    return <StartForm key={target} scopeId={target} onStarted={setRunId}
      onImported={r => { setImported(r); setRunId(r.runId); }} />;
  }

  return (
    <div className="screen-column">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "var(--space-4)" }}>
        <h1>Scan</h1>
        {run && <Badge kind="mode" value={run.mode} />}
      </div>
      {error && <div role="alert"><Banner variant="disconnected" message={error} /></div>}
      {body()}
    </div>
  );
}
