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
  const [auditLoading, setAuditLoading] = useState(false);
  const [integrationsError, setIntegrationsError] = useState<string | null>(null);

  useEffect(() => {
    getAudit().then(r => setEntries(r.entries)).catch(e => setError(`Could not load the audit log. ${String(e)}`));
    getIntegrations().then(r => setIntegrations(r.integrations)).catch(e => setIntegrationsError(String(e)));
  }, []);

  async function loadAudit() {
    setAuditLoading(true);
    try { const r = await getAudit(runId || undefined); setEntries(r.entries); setError(null); }
    catch (e) { setError(`Could not filter the audit log. ${String(e)}`); }
    finally { setAuditLoading(false); }
  }

  async function runVerify() {
    try { const r = await verifyAudit(); setVerify(r); setError(null); } catch (e) { setError(`Could not verify the audit chain. ${String(e)}`); }
  }

  async function generateReport() {
    if (!runId) { setError("Enter a run ID"); return; }
    setLoading(true);
    try { const r = await postReport(runId.trim()); setReport(r); setError(null); }
    catch (e) { setError(`Could not generate the report. ${String(e)}`); }
    finally { setLoading(false); }
  }

  const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

  return (
    <div className="screen-grid">
      <div className="screen-column">
        <h1 className="screen-heading">Reports and audit</h1>
        {error && <div role="alert"><Banner variant="error" message={error} /></div>}
        <div className="toolbar" style={{ marginBottom: "var(--space-3)" }}>
          <Input label="Run ID" value={runId} onChange={setRunId} placeholder="R-0001" />
          <Button variant="secondary" loading={auditLoading} disabled={!runId.trim() && auditLoading} onClick={loadAudit}>Filter audit</Button>
          <Button variant="primary" loading={loading} disabled={!runId.trim()} onClick={generateReport}>Generate report</Button>
        </div>
        {report && (
          <div style={{ padding: "var(--space-3)", border: "1px solid var(--color-border)", borderRadius: "var(--radius)", marginBottom: "var(--space-4)" }}>
            <p><strong>Status:</strong> {report.status}</p>
            {report.reportId && (
              <div style={{ display: "flex", gap: "var(--space-4)", flexWrap: "wrap", marginTop: "var(--space-2)" }}>
                <a href={`${BASE}/api/reports/${report.reportId}/html`} target="_blank" rel="noreferrer">Open HTML report</a>
                {report.pdfPath ? <a href={`${BASE}/api/reports/${report.reportId}/pdf`} target="_blank" rel="noreferrer">Download PDF</a> : <span className="page-note">PDF rendering is unavailable on this host. Open the HTML report and use your browser’s Print or Save as PDF option.{report.pdfError ? ` ${report.pdfError}` : ""}</span>}
              </div>
            )}
          </div>
        )}

        <h2 style={{ marginBottom: "var(--space-2)" }}>Audit log</h2>
        <Button variant="secondary" size="sm" onClick={runVerify} style={{ marginBottom: "var(--space-3)" }}>Verify chain</Button>
        {verify && (
          <p style={{ color: verify.valid ? "var(--color-ok)" : "var(--color-bad)", marginBottom: "var(--space-3)", fontWeight: 600 }}>
            {verify.valid ? "Chain valid" : `First broken: seq ${verify.firstBrokenSeq}`}
          </p>
        )}
        {entries.length === 0 ? <EmptyState message="No audit entries" detail="Audit events appear here once the backend records activity." /> : (
          <div className="table-wrap">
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
                  <td style={{ padding: "var(--space-1) var(--space-2)", fontFamily: "var(--font-mono)" }}>{e.entryHash?.slice(0, 8)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        )}
      </div>

      <div className="screen-column">
        <h2 className="screen-heading">Integration status</h2>
        {integrationsError && <div role="alert"><Banner variant="disconnected" message={`Could not load integrations. ${integrationsError}`} /></div>}
        {integrations.length === 0 ? <EmptyState message={integrationsError ? "Integration status unavailable" : "Loading integration status"} /> : (
          <div className="table-wrap">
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
          </div>
        )}
      </div>
    </div>
  );
}

