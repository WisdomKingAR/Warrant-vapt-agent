"use client";
import React, { useState, useEffect } from "react";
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

  async function load() {
    try {
      const r = await getFindings({ severity: severity || undefined });
      setFindings(r.findings);
    } catch (e) { setError(String(e)); }
  }

  useEffect(() => { load(); const t = setInterval(load, 5000); return () => clearInterval(t); }, [severity]);

  async function openDrawer(f: Finding) {
    const full = await getFinding(f.findingId);
    setSelected(full); setDrawerOpen(true);
  }

  const visible = statusF ? findings.filter(f => f.status === statusF) : findings;

  return (
    <div>
      <h2 style={{ fontSize: "var(--font-size-lg)", marginBottom: "var(--space-4)" }}>Findings</h2>
      {error && <Banner variant="error" message={error} />}

      <div style={{ display: "flex", gap: "var(--space-3)", marginBottom: "var(--space-4)" }}>
        <select value={severity} onChange={e => setSeverity(e.target.value)} style={{ padding: "var(--space-2)", border: "1px solid var(--color-border)", borderRadius: "var(--radius)" }}>
          <option value="">All severities</option>
          {SEVERITIES.filter(Boolean).map(s => <option key={s}>{s}</option>)}
        </select>
        <select value={statusF} onChange={e => setStatusF(e.target.value)} style={{ padding: "var(--space-2)", border: "1px solid var(--color-border)", borderRadius: "var(--radius)" }}>
          <option value="">All statuses</option>
          {STATUSES.filter(Boolean).map(s => <option key={s}>{s}</option>)}
        </select>
      </div>

      {visible.length === 0 ? <EmptyState message="No findings yet." /> : (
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
              <tr key={f.findingId} onClick={() => openDrawer(f)} style={{ cursor: "pointer", borderBottom: "1px solid var(--color-border)", color: f.status === "rejected" ? "var(--color-bad)" : "inherit" }}>
                <td style={{ padding: "var(--space-2)", fontFamily: "var(--font-mono)" }}>{f.findingId}</td>
                <td style={{ padding: "var(--space-2)" }}>{f.title}</td>
                <td style={{ padding: "var(--space-2)", fontFamily: "var(--font-mono)" }}>{f.assetHost}{f.assetPort ? `:${f.assetPort}` : ""}</td>
                <td style={{ padding: "var(--space-2)" }}><Badge kind="severity" value={f.severity} /></td>
                <td style={{ padding: "var(--space-2)" }}><Badge kind="status" value={f.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <EvidenceDrawer finding={selected} open={drawerOpen} onClose={() => setDrawerOpen(false)} />
    </div>
  );
}

