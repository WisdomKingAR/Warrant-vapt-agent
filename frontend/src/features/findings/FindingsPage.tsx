"use client";
import React, { useState, useEffect, useCallback } from "react";
import { Badge } from "@/shared/ui/Badge";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Banner } from "@/shared/ui/Banner";
import { getFinding, getFindings } from "./api";
import { EvidenceDrawer } from "./EvidenceDrawer";
import type { Finding } from "./types";

const SEVERITIES = ["", "info", "low", "medium", "high", "critical"];
const STATUSES = ["", "suspected", "confirmed", "rejected"];

export function FindingsPage() {
  const [findings, setFindings] = useState<Finding[]>([]);
  const [selected, setSelected] = useState<Finding | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [severity, setSeverity] = useState("");
  const [statusF, setStatusF] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      const r = await getFindings({ severity: severity || undefined });
      setFindings(r.findings);
      setError(null);
    } catch (e) { setError(`Could not load findings. ${String(e)}`); }
    finally { setLoading(false); }
  }, [severity]);

  useEffect(() => {
    const first = setTimeout(() => void load(), 0);
    const t = setInterval(() => void load(), 5000);
    return () => { clearTimeout(first); clearInterval(t); };
  }, [load]);

  async function openDrawer(f: Finding) {
    try {
      const full = await getFinding(f.findingId);
      setSelected(full); setDrawerOpen(true); setError(null);
    } catch (e) { setError(`Could not open finding evidence. ${String(e)}`); }
  }

  const visible = statusF ? findings.filter(f => f.status === statusF) : findings;

  return (
    <div>
      <h1 className="screen-heading">Findings</h1>
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}

      <div className="toolbar" style={{ marginBottom: "var(--space-4)" }}>
        <label>Severity
        <select aria-label="Filter by severity" value={severity} onChange={e => setSeverity(e.target.value)} className="select-control">
          <option value="">All severities</option>
          {SEVERITIES.filter(Boolean).map(s => <option key={s}>{s}</option>)}
        </select>
        </label>
        <label>Status
        <select aria-label="Filter by status" value={statusF} onChange={e => setStatusF(e.target.value)} className="select-control">
          <option value="">All statuses</option>
          {STATUSES.filter(Boolean).map(s => <option key={s}>{s}</option>)}
        </select>
        </label>
      </div>

      {loading ? <EmptyState message="Loading findings" detail="Refreshing the finding list." /> : visible.length === 0 ? <EmptyState message="No findings match these filters" detail="Try another severity or status, or check again after a run." /> : (
        <div className="table-wrap">
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "var(--font-size-sm)" }}>
          <thead>
            <tr style={{ borderBottom: "1px solid var(--color-border)", textAlign: "left" }}>
              <th scope="col" style={{ padding: "var(--space-2)" }}>ID</th>
              <th scope="col" style={{ padding: "var(--space-2)" }}>Title</th>
              <th scope="col" style={{ padding: "var(--space-2)" }}>Asset</th>
              <th scope="col" style={{ padding: "var(--space-2)" }}>Severity</th>
              <th scope="col" style={{ padding: "var(--space-2)" }}>Status</th>
            </tr>
          </thead>
          <tbody>
            {visible.map(f => (
              <tr key={f.findingId} style={{ borderBottom: "1px solid var(--color-border)", color: f.status === "rejected" ? "var(--color-bad)" : "inherit" }}>
                <td style={{ padding: "var(--space-2)", fontFamily: "var(--font-mono)" }}>{f.findingId}</td>
                <td style={{ padding: "var(--space-2)" }}><button type="button" onClick={() => openDrawer(f)} aria-label={`Open ${f.title}`} style={{ border: 0, color: "var(--color-accent)", background: "transparent", cursor: "pointer", textAlign: "left", padding: 0 }}>{f.title}</button></td>
                <td style={{ padding: "var(--space-2)", fontFamily: "var(--font-mono)" }}>{f.assetHost}{f.assetPort ? `:${f.assetPort}` : ""}</td>
                <td style={{ padding: "var(--space-2)" }}><Badge kind="severity" value={f.severity} /></td>
                <td style={{ padding: "var(--space-2)" }}><Badge kind="status" value={f.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      )}
      <EvidenceDrawer key={selected?.findingId} finding={selected} open={drawerOpen} onClose={() => setDrawerOpen(false)} />
    </div>
  );
}

