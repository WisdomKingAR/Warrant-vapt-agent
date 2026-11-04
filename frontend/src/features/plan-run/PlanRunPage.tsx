"use client";
import React, { useState, useEffect, useCallback } from "react";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";
import { Banner } from "@/shared/ui/Banner";
import { Badge } from "@/shared/ui/Badge";
import { EmptyState } from "@/shared/ui/EmptyState";
import { PlanStepCard } from "./PlanStepCard";
import { postRun, getRun, postStop } from "./api";
import type { Run } from "./types";

const MODES = ["REPLAY", "LIVE", "IMPORT"];

export function PlanRunPage() {
  const [scopeId, setScopeId] = useState("");
  const [request, setRequest] = useState("");
  const [mode, setMode] = useState("REPLAY");
  const [run, setRun] = useState<Run | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const poll = useCallback(async (runId: string) => {
    try {
      const r = await getRun(runId);
      setRun(r);
      if (r.status === "running") setTimeout(() => poll(runId), 3000);
    } catch { /* ignore */ }
  }, []);

  async function start() {
    if (!scopeId.trim() || !request.trim()) { setError("Scope ID and request are required."); return; }
    setLoading(true); setError(null);
    try {
      const r = await postRun(scopeId.trim(), request.trim(), mode);
      setRun(r);
      if (r.status === "running") setTimeout(() => poll(r.runId), 2000);
    } catch (e) { setError(String(e)); }
    finally { setLoading(false); }
  }

  async function stop() {
    if (!run) return;
    try { await postStop(run.runId); setRun(prev => prev ? { ...prev, status: "stopped" } : prev); }
    catch (e) { setError(String(e)); }
  }

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "var(--space-4)" }}>
        <h2 style={{ fontSize: "var(--font-size-lg)" }}>Plan and Run</h2>
        {run && <Badge kind="mode" value={run.mode} />}
      </div>
      {error && <Banner variant="error" message={error} />}

      {!run ? (
        <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)", maxWidth: 480 }}>
          <Input label="Scope ID" value={scopeId} onChange={setScopeId} placeholder="S-001" required />
          <label style={{ fontWeight: 600 }}>Analyst request</label>
          <textarea value={request} onChange={e => setRequest(e.target.value)} rows={3}
            style={{ padding: "var(--space-2)", border: "1px solid var(--color-border)", borderRadius: "var(--radius)", fontFamily: "var(--font-sans)", resize: "vertical" }} />
          <label style={{ fontWeight: 600 }}>Mode</label>
          <select value={mode} onChange={e => setMode(e.target.value)}
            style={{ padding: "var(--space-2)", border: "1px solid var(--color-border)", borderRadius: "var(--radius)" }}>
            {MODES.map(m => <option key={m}>{m}</option>)}
          </select>
          <Button variant="primary" loading={loading} onClick={start}>Start run</Button>
        </div>
      ) : (
        <div>
          <div style={{ display: "flex", gap: "var(--space-3)", marginBottom: "var(--space-4)", alignItems: "center" }}>
            <code style={{ fontFamily: "var(--font-mono)", fontSize: "var(--font-size-sm)" }}>{run.runId}</code>
            <Badge kind="status" value={run.status} />
            {run.status === "running" && <Button variant="danger" size="sm" onClick={stop}>Stop</Button>}
            {run.stopReason && <span style={{ color: "var(--color-text-muted)", fontSize: "var(--font-size-sm)" }}>Stopped: {run.stopReason}</span>}
          </div>
          {run.actions.length === 0 ? (
            <EmptyState message="No actions yet. The planner will propose the first step." />
          ) : (
            run.actions.map(a => <PlanStepCard key={a.actionId} action={a} />)
          )}
        </div>
      )}
    </div>
  );
}

