"use client";
import React, { useEffect, useState } from "react";
import { errorMessage } from "@/shared/api/client";
import { Badge } from "@/shared/ui/Badge";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Banner } from "@/shared/ui/Banner";
import { getIntegrations } from "./api";
import type { IntegrationRow } from "./types";

const HEADINGS = ["Tool", "Status", "Mode", "Notes"];
const cell: React.CSSProperties = { padding: "var(--space-2)" };

export function IntegrationStatus() {
  const [rows, setRows] = useState<IntegrationRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getIntegrations()
      .then(r => setRows(r.integrations))
      .catch(e => setError(errorMessage(e)));
  }, []);

  return (
    <section style={{ marginTop: "var(--space-5)" }}>
      <h2 style={{ marginBottom: "var(--space-2)" }}>Integration status</h2>
      {error && <div role="alert"><Banner variant="disconnected" message={`Could not load integrations. ${error}`} /></div>}
      {!rows ? <EmptyState message={error ? "Integration status unavailable" : "Loading integration status"} />
        : rows.length === 0 ? <EmptyState message="No integrations listed" />
        : (
          <div className="table-wrap">
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "var(--font-size-sm)" }}>
              <thead>
                <tr style={{ borderBottom: "1px solid var(--color-border)", textAlign: "left" }}>
                  {HEADINGS.map(h => <th key={h} scope="col" style={cell}>{h}</th>)}
                </tr>
              </thead>
              <tbody>
                {rows.map(i => (
                  <tr key={i.tool} style={{ borderBottom: "1px solid var(--color-border)" }}>
                    <td style={{ ...cell, fontWeight: 600 }}>{i.tool}</td>
                    <td style={cell}>{i.status}</td>
                    <td style={cell}><Badge kind="mode" value={i.mode} /></td>
                    <td style={{ ...cell, color: "var(--color-text-muted)" }}>{i.notes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
    </section>
  );
}
