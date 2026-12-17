"use client";
import React, { useState, useEffect } from "react";
import Link from "next/link";
import { useScope, useRun } from "@/app/providers";
import { errorMessage } from "@/shared/api/client";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";
import { Banner } from "@/shared/ui/Banner";
import { Badge } from "@/shared/ui/Badge";
import { EmptyState } from "@/shared/ui/EmptyState";
import { PlanStepCard } from "./PlanStepCard";
import { postRun, getRun, postStop, postImport, postResume, startRunLoop, getScopeSummary, getReadiness } from "./api";
import type { ImportResult } from "./api";
import type { Run, ScopeSummary, Readiness } from "./types";

const MODES = [
  { value: "REPLAY", label: "REPLAY · scripted demo by the project team (target 192.168.1.1)" },
  { value: "LIVE", label: "LIVE · your own targets, real tools, real model" },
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
  const [scopeInfo, setScopeInfo] = useState<ScopeSummary | null>(null);
  const [readiness, setReadiness] = useState<Readiness | null>(null);
  const { runId: savedRunId, setRunId, restored } = useRun();

  // Show which scope this run will use, so it never "disappears".
  useEffect(() => {
    if (!scopeIdFromCtx.trim()) return;
    let cancelled = false;
    getScopeSummary(scopeIdFromCtx.trim())
      .then(s => { if (!cancelled) setScopeInfo(s); })
      .catch(() => { if (!cancelled) setScopeInfo(null); });
    return () => { cancelled = true; };
  }, [scopeIdFromCtx]);

  // Tell the analyst up front what a LIVE run is missing.
  useEffect(() => {
    if (mode !== "LIVE") return;
    getReadiness().then(setReadiness).catch(() => setReadiness(null));
  }, [mode]);

  // Coming back to this page: show the run that was started earlier.
  useEffect(() => {
    if (!restored || !savedRunId || run) return;
    getRun(savedRunId).then(setRun).catch(() => setRunId(null));
  }, [restored, savedRunId, run, setRunId]);

  // Refresh while the run is working or waiting for approval. The timer is cleaned up when the page closes.
  useEffect(() => {
    if (!run || (run.status !== "running" && run.status !== "held")) return;
    const id = setInterval(() => {
      getRun(run.runId).then(setRun).catch(e => setError(`Could not refresh run status. ${errorMessage(e)}`));
    }, 2500);
    return () => clearInterval(id);
  }, [run]);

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
        const created = await postRun(scopeIdFromCtx.trim(), request.trim(), mode);
        const r = await getRun(created.runId);
        setRun(r); setRunId(r.runId); setImportResult(null);
        if (r.status === "running") {
          // The loop request stays open until the run ends. The timer above shows progress.
          void startRunLoop(r.runId)
            .then(() => getRun(r.runId).then(setRun))
            .catch(e => setError(`The run could not continue. ${errorMessage(e)}`));
        }
      }
    } catch (e) { setError(errorMessage(e)); }
    finally { setLoading(false); }
  }

  // For a decision already made whose resume call did not get through.
  async function continueRun() {
    if (!run) return;
    setError(null);
    try {
      await postResume(run.runId);
      setRun(await getRun(run.runId));
    } catch (e) { setError(errorMessage(e)); }
  }

  async function stop() {
    if (!run) return;
    try { await postStop(run.runId); setRun(prev => prev ? { ...prev, status: "stopped" } : prev); }
    catch (e) { setError(errorMessage(e)); }
  }

  const shownScope = scopeIdFromCtx.trim() ? scopeInfo : null;
  const replayMismatch = mode === "REPLAY" && !!shownScope
    && !shownScope.targets.some(t => t.startsWith("192.168.1.1"));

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
          <p style={{ marginTop: "var(--space-3)" }}><Link href="/findings">Review findings</Link></p>
          <Button variant="secondary" style={{ marginTop: "var(--space-4)" }} onClick={() => { setImportResult(null); setImportFile(null); }}>Import another file</Button>
        </section>
      ) : !run ? (
        <div className="form-stack" style={{ maxWidth: 560 }}>
          {shownScope ? (
            <div style={{ padding: "var(--space-3)", background: "var(--color-surface)", borderRadius: "var(--radius)" }}>
              <p><strong>Scope</strong> <code>{shownScope.scopeId}</code> · tools: {shownScope.allowedTools.join(", ")}</p>
              <p className="page-note" style={{ margin: 0 }}>Targets: {shownScope.targets.join(", ")}{shownScope.exclusions.length ? ` · excluded: ${shownScope.exclusions.join(", ")}` : ""}</p>
            </div>
          ) : (
            <Banner variant="info" message="No scope registered yet. Register one on the Scope tab, or type a scope ID below." />
          )}
          <Input label="Scope ID" value={scopeIdFromCtx} onChange={setScopeIdFromCtx} placeholder="S-0001" required />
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
          {replayMismatch && <Banner variant="held" message="REPLAY is a scripted demo for target 192.168.1.1. Your scope will not match it. Choose LIVE to test your own target." />}
          {mode === "LIVE" && readiness && (readiness.liveBlockers.length > 0
            ? <Banner variant="error" message={`LIVE is not ready. ${readiness.liveBlockers.join(" ")}`} />
            : <Banner variant="info" message={`LIVE is ready. ZAP ${readiness.tools.zap.version ?? ""} is reachable and a model provider is configured.`} />)}
          {mode === "LIVE" && <p className="page-note">Live tools run only against targets allowed by the registered scope.</p>}
          <Button variant="primary" loading={loading} disabled={!scopeIdFromCtx.trim() || (mode === "IMPORT" ? !importFile : !request.trim())} onClick={start}>{mode === "IMPORT" ? "Import findings" : "Start run"}</Button>
        </div>
      ) : (
        <div>
          <div style={{ display: "flex", gap: "var(--space-3)", marginBottom: "var(--space-4)", alignItems: "center" }}>
            <code style={{ fontFamily: "var(--font-mono)", fontSize: "var(--font-size-sm)" }}>{run.runId}</code>
            <Badge kind="status" value={run.status} />
            {(run.status === "running" || run.status === "held") && <Button variant="danger" size="sm" onClick={stop}>Stop</Button>}
            {run.status !== "held" && run.stopReason && <span style={{ color: "var(--color-text-muted)", fontSize: "var(--font-size-sm)" }}>Stopped: {run.stopReason}</span>}
          </div>
          {run.status === "held" && <Banner variant="held" message="This run is paused. An action is waiting for human approval."
            action={<span style={{ display: "flex", gap: "var(--space-3)" }}>
              <Link href="/approvals" className="button-link">Go to approvals →</Link>
              <Button variant="secondary" size="sm" onClick={continueRun}>Continue run</Button>
            </span>} />}
          {run.stopDetail && <Banner variant="error" message={`Why it stopped: ${run.stopDetail}`} />}
          {run.actions.length === 0 ? (
            <EmptyState message={run.status === "running" ? "Waiting for the first action" : "No actions recorded"}
              detail={run.status === "running" ? "Run status refreshes automatically." : "The run ended before any action was recorded."} />
          ) : (
            run.actions.map((a, i) => <PlanStepCard key={a.actionId} action={a} step={i + 1} />)
          )}
          {run.status !== "running" && run.status !== "held" && (
            <div style={{ display: "flex", gap: "var(--space-3)", alignItems: "center", marginTop: "var(--space-4)" }}>
              <Link href="/findings" className="button-link">See findings →</Link>
              <Button variant="secondary" onClick={() => { setRun(null); setRunId(null); setError(null); }}>Start another run</Button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}



