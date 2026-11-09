"use client";
import React, { useState, useCallback } from "react";
import { useScope } from "@/app/providers";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";
import { Banner } from "@/shared/ui/Banner";
import { Badge } from "@/shared/ui/Badge";
import { EmptyState } from "@/shared/ui/EmptyState";
import { PlanStepCard } from "./PlanStepCard";
import { postRun, getRun, postStop, postImport, startRunLoop } from "./api";
import type { ImportResult } from "./api";
import type { Run } from "./types";

const MODES = [
  { value: "REPLAY", label: "REPLAY · deterministic fixtures" },
  { value: "LIVE", label: "LIVE · authorized tools only" },
  { value: "IMPORT", label: "IMPORT · saved scanner export" },
];

export function PlanRunPage() {
  const { scopeId: scopeIdFromCtx, setScopeId: setScopeIdFromCtx } = useScope();
  const [request, setRequest] = useState("");
  const [mode, setMode] = useState("REPLAY");
  const [run, setRun] = useState<Run | null>(null);
  const [importResult, setImportResult] = useState<ImportResult | null>(null);
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importFormat, setImportFormat] = useState("nessus");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const poll = useCallback(async (runId: string) => {
    try {
      const r = await getRun(runId);
      setRun(r);
      if (r.status === "running") setTimeout(() => poll(runId), 3000);
    } catch (e) { setError(`Could not refresh run status. ${String(e)}`); }
  }, []);

  async function start() {
    if (!scopeIdFromCtx.trim()) { setError("Enter a scope ID."); return; }
    if (mode === "IMPORT" && !importFile) { setError("Choose a scanner XML export to import."); return; }
    if (mode !== "IMPORT" && !request.trim()) { setError("Enter an analyst request."); return; }
    setLoading(true); setError(null);
    try {
      if (mode === "IMPORT" && importFile) {
        setImportResult(await postImport(scopeIdFromCtx.trim(), importFormat, importFile));
        setRun(null);
      } else {
        const r = await postRun(scopeIdFromCtx.trim(), request.trim(), mode);
        setRun(r); setImportResult(null);
        if (r.status === "running") {
          void startRunLoop(r.runId).catch(e => setError(`Run stopped unexpectedly. ${String(e)}`));
          setTimeout(() => poll(r.runId), 1500);
        }
      }
    } catch (e) { setError(String(e)); }
    finally { setLoading(false); }
  }

  async function stop() {
    if (!run) return;
    try { await postStop(run.runId); setRun(prev => prev ? { ...prev, status: "stopped" } : prev); }
    catch (e) { setError(String(e)); }
  }

  return (
    <div className="screen-column">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "var(--space-4)" }} suppressHydrationWarning>
        <h1>Plan and run</h1>
        {run && <Badge kind="mode" value={run.mode} />}
      </div>
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}

      {importResult ? (
        <section aria-live="polite" style={{ maxWidth: 680 }}>
          <p><strong>Import run</strong> <code>{importResult.runId}</code> <Badge kind="mode" value="IMPORT" /></p>
          <p style={{ marginTop: "var(--space-3)" }}>{importResult.imported.length} of {importResult.total} findings accepted into scope.</p>
          {importResult.rejected.length > 0 && <div role="status" style={{ marginTop: "var(--space-3)" }}>
            <h2>Rejected records</h2>
            <ul>{importResult.rejected.map((item, i) => <li key={`${item.host}-${i}`}><code>{item.host}</code> · {item.reason}</li>)}</ul>
          </div>}
          <p style={{ marginTop: "var(--space-3)" }}><a href="/findings">Review findings</a></p>
          <Button variant="secondary" style={{ marginTop: "var(--space-4)" }} onClick={() => { setImportResult(null); setImportFile(null); }}>Import another file</Button>
        </section>
      ) : !run ? (
        <div className="form-stack" style={{ maxWidth: 560 }}>
          <Input label="Scope ID" value={scopeIdFromCtx} onChange={setScopeIdFromCtx} placeholder="S-001" required />
          <label className="field-label" htmlFor="run-mode">Run mode</label>
          <select id="run-mode" className="select-control" value={mode} onChange={e => setMode(e.target.value)}>
            {MODES.map(m => <option key={m.value} value={m.value}>{m.label}</option>)}
          </select>
          {mode === "IMPORT" ? <>
            <label className="field-label" htmlFor="import-format">Scanner format</label>
            <select id="import-format" className="select-control" value={importFormat} onChange={e => setImportFormat(e.target.value)}>
              <option value="greenbone">Greenbone / OpenVAS XML</option>
              <option value="nessus">Nessus XML</option>
              <option value="burp">Burp Suite XML</option>
            </select>
            <label className="field-label" htmlFor="import-file">XML export, up to 10 MB</label>
            <input id="import-file" type="file" accept=".xml,text/xml,application/xml" onChange={e => setImportFile(e.target.files?.[0] ?? null)} />
            <p className="page-note">Imported findings are checked against this scope. Out of scope assets are listed as rejected.</p>
          </> : <>
            <label className="field-label" htmlFor="analyst-request">Analyst request</label>
            <textarea value={request} onChange={e => setRequest(e.target.value)} rows={3}
              id="analyst-request" className="text-area" placeholder="Review the authorized web service for exposed security issues." />
          </>}
          {mode === "LIVE" && <p className="page-note">Live tools run only against targets allowed by the registered scope.</p>}
          <Button variant="primary" loading={loading} disabled={!scopeIdFromCtx.trim() || (mode === "IMPORT" ? !importFile : !request.trim())} onClick={start}>{mode === "IMPORT" ? "Import findings" : "Start run"}</Button>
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
            <EmptyState message={run.status === "running" ? "Waiting for the first action" : "No actions recorded"}
              detail={run.status === "running" ? "Run status refreshes automatically." : "The run ended before any action was recorded."} />
          ) : (
            run.actions.map(a => <PlanStepCard key={a.actionId} action={a} />)
          )}
          {run.status !== "running" && <Button variant="secondary" onClick={() => { setRun(null); setError(null); }}>Start another run</Button>}
        </div>
      )}
    </div>
  );
}

