"use client";
import React, { useRef, useState } from "react";
import Link from "next/link";
import { useRun } from "@/app/providers";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Banner } from "@/shared/ui/Banner";
import { EvidencePanel } from "./EvidencePanel";
import { FindingsList } from "./FindingsList";
import { SeverityBar } from "./SeverityBar";
import { useFindings } from "./useFindings";

const SEVERITIES = ["info", "low", "medium", "high", "critical"];
const STATUSES = ["suspected", "confirmed", "rejected"];

export function FindingsPage() {
  const { runId, restored } = useRun();
  const [showAll, setShowAll] = useState(false);
  const [picked, setPicked] = useState<string | null>(null);
  const panel = useRef<HTMLElement>(null);
  const [severity, setSeverity] = useState("");
  const [statusF, setStatusF] = useState("");
  const noRun = restored && !showAll && !runId;
  const { findings, loading, error, disconnected } = useFindings(
    restored && !noRun, showAll ? null : runId, severity,
  );

  const visible = statusF ? findings.filter(f => f.status === statusF) : findings;
  const filtered = Boolean(severity || statusF);
  // The first finding opens by itself and stays open when newer ones arrive.
  const selectedId = visible.some(f => f.findingId === picked) ? picked : visible[0]?.findingId ?? null;
  if (selectedId && selectedId !== picked) setPicked(selectedId);
  const unverified = visible.length > 0 && visible.every(f => f.status === "suspected");
  const noun = visible.length === 1 ? "finding" : "findings";

  function select(id: string) {
    setPicked(id);
    panel.current?.scrollIntoView({ block: "nearest" });
  }

  function content() {
    if (noRun) return (
      <div className="narrow">
        <EmptyState message="No run yet" detail="Start a scan to see its findings here." />
        <Link href="/run" className="button-link">Go to Scan</Link>
      </div>
    );
    if (loading) return <EmptyState message="Loading findings" />;
    if (error && findings.length === 0) return <EmptyState message="Findings unavailable" />;
    if (visible.length === 0) return (
      <div className="narrow">
        <EmptyState
          message={filtered ? "No findings match these filters" : "No findings yet"}
          detail={filtered ? "Try another severity or status." : "Run a scan, or wait for the current scan to report."}
        />
        <Link href="/run" className="button-link">Go to Scan</Link>
      </div>
    );
    return (
      <>
        <SeverityBar findings={visible} />
        <div className="cols">
          <FindingsList findings={visible} selectedId={selectedId} onSelect={select} />
          <aside ref={panel} aria-label="Evidence">{selectedId && <EvidencePanel key={selectedId} findingId={selectedId} />}</aside>
        </div>
      </>
    );
  }

  return (
    <div>
      <div className="page-head">
        <div>
          <h1>{visible.length ? `${visible.length} ${noun}${unverified ? " to check" : ""}` : "Findings"}</h1>
          <p className="muted">Suspected means a tool reported it and nobody has verified it. Confirmed means an analyst marked it as true.</p>
        </div>
        <Link href="/report" className="button-link primary">Continue to report</Link>
      </div>
      {error && <div role="alert"><Banner variant={disconnected ? "disconnected" : "error"} message={error} /></div>}

      <div className="toolbar" style={{ marginBottom: "var(--space-4)" }}>
        <label>Severity
          <select value={severity} onChange={e => setSeverity(e.target.value)} className="select-control">
            <option value="">All severities</option>
            {SEVERITIES.map(s => <option key={s}>{s}</option>)}
          </select>
        </label>
        <label>Status
          <select value={statusF} onChange={e => setStatusF(e.target.value)} className="select-control">
            <option value="">All statuses</option>
            {STATUSES.map(s => <option key={s}>{s}</option>)}
          </select>
        </label>
        <label style={{ display: "inline-flex", alignItems: "center", gap: "var(--space-2)", minHeight: 40 }}>
          <input type="checkbox" checked={showAll} onChange={e => setShowAll(e.target.checked)} />
          Show all runs
        </label>
      </div>

      {!showAll && runId && <p className="muted small">Showing run {runId}.</p>}
      {content()}
    </div>
  );
}
