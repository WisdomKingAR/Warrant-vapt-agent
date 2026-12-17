"use client";
import React, { useState } from "react";
import Link from "next/link";
import { useRun } from "@/app/providers";
import { errorMessage } from "@/shared/api/client";
import { Button } from "@/shared/ui/Button";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Banner } from "@/shared/ui/Banner";
import { postReport } from "./api";
import { AuditLog } from "./AuditLog";
import { IntegrationStatus } from "./IntegrationStatus";
import type { Report } from "./types";

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export function ReportAuditPage() {
  const { runId, restored } = useRun();
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [detailsOpen, setDetailsOpen] = useState(false);
  const current = report && report.runId === runId ? report : null;

  async function generateReport() {
    if (!runId) return;
    setLoading(true); setError(null);
    try { setReport(await postReport(runId)); }
    catch (e) { setError(`Could not generate the report. ${errorMessage(e)}`); }
    finally { setLoading(false); }
  }

  function content() {
    if (!restored) return <EmptyState message="Loading" />;
    if (!runId) return (
      <div style={{ textAlign: "center" }}>
        <EmptyState message="No run yet" detail="Start a scan before you make a report." />
        <Link href="/run" className="button-link">Go to Scan</Link>
      </div>
    );
    return (
      <>
        <p style={{ marginBottom: "var(--space-3)" }}>Make a report for run {runId}.</p>
        <Button variant="primary" loading={loading} onClick={generateReport}>Generate report</Button>
        {current && (
          <div role="status" style={{ marginTop: "var(--space-4)" }}>
            <p style={{ marginBottom: "var(--space-2)" }}><strong>Status:</strong> {current.status}</p>
            {current.reportId && (
              <div style={{ display: "flex", gap: "var(--space-4)", flexWrap: "wrap", alignItems: "center" }}>
                <a className="button-link" href={`${BASE}/api/reports/${current.reportId}/html`} target="_blank" rel="noreferrer">Open report</a>
                {current.pdfPath
                  ? <a href={`${BASE}/api/reports/${current.reportId}/pdf`} target="_blank" rel="noreferrer">Download PDF</a>
                  : <span style={{ color: "var(--color-text-muted)", fontSize: "var(--font-size-sm)" }}>PDF rendering is unavailable on this host. Open the report and use your browser’s Print or Save as PDF option.</span>}
              </div>
            )}
          </div>
        )}
      </>
    );
  }

  return (
    <div>
      <h1 className="screen-heading">Report</h1>
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}
      {content()}
      <details style={{ marginTop: "var(--space-6)" }} onToggle={e => setDetailsOpen(e.currentTarget.open)}>
        <summary style={{ cursor: "pointer", fontWeight: 600, padding: "var(--space-2) 0" }}>Details</summary>
        {detailsOpen && (
          <>
            <AuditLog runId={runId} />
            <IntegrationStatus />
          </>
        )}
      </details>
    </div>
  );
}
