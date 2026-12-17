"use client";
import React, { useState } from "react";
import Link from "next/link";
import { useRun } from "@/app/providers";
import { errorMessage } from "@/shared/api/client";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Banner } from "@/shared/ui/Banner";
import { getFinding } from "./api";
import { EvidenceDrawer } from "./EvidenceDrawer";
import { FindingsTable } from "./FindingsTable";
import { useFindings } from "./useFindings";
import type { Finding } from "./types";

const SEVERITIES = ["info", "low", "medium", "high", "critical"];
const STATUSES = ["suspected", "confirmed", "rejected"];

export function FindingsPage() {
  const { runId, restored } = useRun();
  const [showAll, setShowAll] = useState(false);
  const [selected, setSelected] = useState<Finding | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [severity, setSeverity] = useState("");
  const [statusF, setStatusF] = useState("");
  const [openError, setOpenError] = useState<string | null>(null);
  const noRun = restored && !showAll && !runId;
  const { findings, loading, error, disconnected } = useFindings(
    restored && !noRun, showAll ? null : runId, severity,
  );

  async function openDrawer(f: Finding) {
    try {
      setSelected(await getFinding(f.findingId));
      setDrawerOpen(true); setOpenError(null);
    } catch (e) { setOpenError(`Could not open finding evidence. ${errorMessage(e)}`); }
  }

  const visible = statusF ? findings.filter(f => f.status === statusF) : findings;
  const filtered = Boolean(severity || statusF);

  function content() {
    if (noRun) return (
      <div style={{ textAlign: "center" }}>
        <EmptyState message="No run yet" detail="Start a scan to see its findings here." />
        <Link href="/run" className="button-link">Go to Scan</Link>
      </div>
    );
    if (loading) return <EmptyState message="Loading findings" />;
    if (error && findings.length === 0) return <EmptyState message="Findings unavailable" />;
    if (visible.length === 0) return (
      <div style={{ textAlign: "center" }}>
        <EmptyState
          message={filtered ? "No findings match these filters" : "No findings yet"}
          detail={filtered ? "Try another severity or status." : "Run a scan, or wait for the current scan to report."}
        />
        <Link href="/run" className="button-link">Go to Scan</Link>
      </div>
    );
    return <FindingsTable findings={visible} onOpen={openDrawer} />;
  }

  return (
    <div>
      <h1 className="screen-heading">Findings</h1>
      <p style={{ marginBottom: "var(--space-3)" }}>
        Suspected means a tool reported it and nobody has verified it. Confirmed means an analyst marked it as true.
      </p>
      {error && <div role="alert"><Banner variant={disconnected ? "disconnected" : "error"} message={error} /></div>}
      {openError && <div role="alert"><Banner variant="error" message={openError} /></div>}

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

      {!showAll && runId && <p style={{ marginBottom: "var(--space-3)", color: "var(--color-text-muted)" }}>Showing run {runId}.</p>}
      {content()}
      <p style={{ marginTop: "var(--space-5)" }}><Link href="/report" className="button-link">Continue to report</Link></p>
      <EvidenceDrawer key={selected?.findingId} finding={selected} open={drawerOpen} onClose={() => setDrawerOpen(false)} />
    </div>
  );
}
