"use client";
import React, { useEffect, useState } from "react";
import { errorMessage } from "@/shared/api/client";
import { Banner } from "@/shared/ui/Banner";
import { Button } from "@/shared/ui/Button";
import { getReadiness, getScopeSummary, postImport, postRun } from "./api";
import type { ImportResult } from "./api";
import { ImportFields } from "./ImportFields";
import { launchLoop } from "./startDemoRun";
import type { Readiness, ScopeSummary } from "./types";

const MODES = [
  { value: "REPLAY", label: "REPLAY · scripted demo by the project team (target 192.168.1.1)" },
  { value: "LIVE", label: "LIVE · scan your own target with real tools and a real model" },
  { value: "IMPORT", label: "IMPORT · load results saved from another scanner" },
];

interface Props { scopeId: string; onStarted: (runId: string) => void; onImported: (r: ImportResult) => void; }

export function StartForm({ scopeId, onStarted, onImported }: Props) {
  const [picked, setPicked] = useState("");
  const [request, setRequest] = useState("");
  const [format, setFormat] = useState("nessus");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [scope, setScope] = useState<ScopeSummary | null>(null);
  const [readiness, setReadiness] = useState<Readiness | null>(null);
  // REPLAY only has recordings for the demo target, so your own target starts on LIVE.
  const demoTarget = Boolean(scope?.targets.some(t => t.startsWith("192.168.1.1")));
  const mode = picked || (demoTarget ? "REPLAY" : "LIVE");
  const importing = mode === "IMPORT";

  useEffect(() => {
    let cancelled = false;
    getScopeSummary(scopeId)
      .then(s => { if (!cancelled) setScope(s); })
      .catch(e => { if (!cancelled) setError(`Could not load your target. ${errorMessage(e)}`); });
    return () => { cancelled = true; };
  }, [scopeId]);

  useEffect(() => {
    if (mode !== "LIVE") return;
    getReadiness().then(setReadiness).catch(() => setReadiness(null));
  }, [mode]);

  async function start() {
    setBusy(true); setError(null);
    try {
      if (importing) {
        if (file) onImported(await postImport(scopeId, format, file));
      } else {
        const { runId } = await postRun(scopeId, request.trim(), mode);
        launchLoop(runId);
        onStarted(runId);
      }
    } catch (e) { setError(errorMessage(e)); }
    finally { setBusy(false); }
  }

  const mismatch = mode === "REPLAY" && !demoTarget;

  return (
    <div className="form-stack narrow">
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}
      {scope && (
        <p>Target: <strong>{scope.targets.join(", ")}</strong>
          {scope.exclusions.length > 0 && `. Left out: ${scope.exclusions.join(", ")}`}. Tools: {scope.allowedTools.join(", ")}.</p>
      )}
      <label className="field-label" htmlFor="run-mode">Kind of scan</label>
      <select id="run-mode" className="select-control" value={mode} onChange={e => { setPicked(e.target.value); setFile(null); }}>
        {MODES.map(m => <option key={m.value} value={m.value}>{m.label}</option>)}
      </select>
      {importing ? <ImportFields format={format} onFormat={setFormat} onFile={setFile} /> : <>
        <label className="field-label" htmlFor="analyst-request">What should the scan look for?</label>
        <textarea id="analyst-request" className="text-area" rows={3} value={request} onChange={e => setRequest(e.target.value)}
          placeholder="Review the web service for security issues." />
      </>}
      {scope && mismatch && <Banner variant="held" message="REPLAY only works for the demo target 192.168.1.1. Choose LIVE to test your own target." />}
      {mode === "LIVE" && readiness && (readiness.liveBlockers.length > 0
        ? <Banner variant="error" message={`LIVE is not ready. ${readiness.liveBlockers.join(" ")}`} />
        : <Banner variant="info" message="LIVE is ready. The scanner and a model provider are available." />)}
      <Button variant="primary" disabled={busy || !scope || mismatch || (importing ? !file : !request.trim())} onClick={start}>
        {busy ? "Please wait" : importing ? "Import results" : "Start scan"}
      </Button>
    </div>
  );
}
