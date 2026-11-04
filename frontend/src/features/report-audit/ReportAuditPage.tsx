"use client";
import React, { useState, useEffect } from "react";
import { Button } from "@/shared/ui/Button";
import { Badge } from "@/shared/ui/Badge";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Banner } from "@/shared/ui/Banner";
import { Input } from "@/shared/ui/Input";
import { getAudit, verifyAudit, postReport, getIntegrations } from "./api";
import type { AuditEntry, Report, IntegrationRow } from "./types";

export function ReportAuditPage() {
  const [runId, setRunId] = useState("");
  const [entries, setEntries] = useState<AuditEntry[]>([]);
  const [verify, setVerify] = useState<{ valid: boolean; firstBrokenSeq?: number } | null>(null);
  const [integrations, setIntegrations] = useState<IntegrationRow[]>([]);
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    getAudit().then(r => setEntries(r.entries)).catch(() => {});
    getIntegrations().then(r => setIntegrations(r.integrations)).catch(() => {});
  }, []);

  async function loadAudit() {
    try { const r = await getAudit(runId || undefined); setEntries(r.entries); } catch (e) { setError(String(e)); }
  }

  async function runVerify() {
    try { const r = await verifyAudit(); setVerify(r); } catch (e) { setError(String(e)); }
  }

  async function generateReport() {
    if (!runId) { setError("Enter a run ID"); return; }
    setLoading(true);
    try { const r = await postReport(runId); setReport(r); } catch (e) { setError(String(e)); }
    finally { setLoading(false); }
  }

  const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "var(--space-6)" }}>
      <div>
        <h2 style={{ fontSize: "var(--font-size-lg)", marginBottom: "var(--space-4)" }}>Report</h2>
        {error && <Banner variant="error" message={error} />}
        <div style={{ display: "flex", gap: "var(--space-2)", marginBottom: "var(--space-3)" }}>
          <Input label="" value={runId} onChange={setRunId} placeholder="Run ID" />
          <Button variant="secondary" onClick={loadAudit}>Filter audit</Button>
          <Button variant="primary" loading={loading} onClick={generateReport}>Generate</Button>
        </div>
        {report && (
          <div style={{ padding: "var(--space-3)", border: "1px solid var(--color-border)", borderRadius: "var(--radius)", marginBottom: "var(--space-4)" }}>
            <p><strong>Status:</strong> {report.status}</p>
            {report.reportId && (
              <a href={`${BASE}/api/reports/${report.reportId}/html`} target="_blank" rel="noreferrer">
                Download HTML report
              </a>
            )}
          </div>
        )}

        <h3 style={{ fontSize: "var(--font-size-base)", fontWeight: 600, marginBottom: "var(--space-2)" }}>Audit log</h3>
        <Button variant="secondary" size="sm" onClick={runVerify} style={{ marginBottom: "var(--space-3)" }}>Verify chain</Button>
        {verify && (
          <p style={{ color: verify.valid ? "var(--color-ok)" : "var(--color-bad)", marginBottom: "var(--space-3)", fontWeight: 600 }}>
            {verify.valid ? "Chain valid" : `First broken: seq ${verify.firstBrokenSeq}`}
          </p>
        )}
        {entries.length === 0 ? <EmptyState message="No audit entries." /> : (
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "var(--font-size-sm)" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid var(--color-border)", textAlign: "left" }}>
                <th scope="col" style={{ padding: "var(--space-1) var(--space-2)" }}>Seq</th>
                <th scope="col" style={{ padding: "var(--space-1) var(--space-2)" }}>Actor</th>
                <th scope="col" style={{ padding: "var(--space-1) var(--space-2)" }}>Event</th>
                <th scope="col" style={{ padding: "var(--space-1) var(--space-2)" }}>Hash</th>
              </tr>
            </thead>
            <tbody>
              {entries.map(e => (
                <tr key={e.seq} style={{ borderBottom: "1px solid var(--color-border)" }}>
                  <td style={{ padding: "var(--space-1) var(--space-2)" }}>{e.seq}</td>
                  <td style={{ padding: "var(--space-1) var(--space-2)" }}>{e.actor}</td>
                  <td style={{ padding: "var(--space-1) var(--space-2)" }}>{e.event}</td>
                  <td style={{ padding: "var(--space-1) var(--space-2)", fontFamily: "var(--font-mono)" }}>{e.hash?.slice(0, 8)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div>
        <h2 style={{ fontSize: "var(--font-size-lg)", marginBottom: "var(--space-4)" }}>Integrations</h2>
        {integrations.length === 0 ? <EmptyState message="Loading integrations…" /> : (
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "var(--font-size-sm)" }}>
            <thead>
              <tr style={{ borderBottom: "1px solid var(--color-border)", textAlign: "left" }}>
                <th scope="col" style={{ padding: "var(--space-2)" }}>Tool</th>
                <th scope="col" style={{ padding: "var(--space-2)" }}>Status</th>
                <th scope="col" style={{ padding: "var(--space-2)" }}>Mode</th>
                <th scope="col" style={{ padding: "var(--space-2)" }}>Notes</th>
              </tr>
            </thead>
            <tbody>
              {integrations.map(i => (
                <tr key={i.tool} style={{ borderBottom: "1px solid var(--color-border)" }}>
                  <td style={{ padding: "var(--space-2)", fontWeight: 600 }}>{i.tool}</td>
                  <td style={{ padding: "var(--space-2)" }}>{i.status}</td>
                  <td style={{ padding: "var(--space-2)" }}><Badge kind="mode" value={i.mode} /></td>
                  <td style={{ padding: "var(--space-2)", color: "var(--color-text-muted)" }}>{i.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

