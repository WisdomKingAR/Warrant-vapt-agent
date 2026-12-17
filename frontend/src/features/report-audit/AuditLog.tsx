"use client";
import React, { useEffect, useState } from "react";
import { errorMessage } from "@/shared/api/client";
import { Button } from "@/shared/ui/Button";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Banner } from "@/shared/ui/Banner";
import { getAudit, verifyAudit } from "./api";
import type { AuditEntry } from "./types";

const HEADINGS = ["Seq", "Actor", "Event", "Hash"];
const cell: React.CSSProperties = { padding: "var(--space-1) var(--space-2)" };

export function AuditLog({ runId }: { runId: string | null }) {
  const [onlyRun, setOnlyRun] = useState(false);
  const filter = onlyRun && runId ? runId : "";
  const [result, setResult] = useState<{ filter: string; entries: AuditEntry[]; error: string | null } | null>(null);
  const [verify, setVerify] = useState<{ valid: boolean; firstBrokenSeq?: number } | null>(null);
  const [verifyError, setVerifyError] = useState<string | null>(null);
  const [verifying, setVerifying] = useState(false);

  useEffect(() => {
    let active = true;
    getAudit(filter || undefined)
      .then(r => { if (active) setResult({ filter, entries: r.entries, error: null }); })
      .catch(e => { if (active) setResult({ filter, entries: [], error: `Could not load the audit log. ${errorMessage(e)}` }); });
    return () => { active = false; };
  }, [filter]);

  async function runVerify() {
    setVerifying(true);
    try { setVerify(await verifyAudit()); setVerifyError(null); }
    catch (e) { setVerify(null); setVerifyError(`Could not verify the audit chain. ${errorMessage(e)}`); }
    finally { setVerifying(false); }
  }

  const current = result?.filter === filter ? result : null;

  return (
    <section style={{ marginTop: "var(--space-4)" }}>
      <h2 style={{ marginBottom: "var(--space-2)" }}>Audit log</h2>
      <div className="toolbar" style={{ alignItems: "center", marginBottom: "var(--space-3)" }}>
        <Button variant="secondary" size="sm" loading={verifying} onClick={runVerify}>Verify chain</Button>
        {runId && (
          <label style={{ display: "inline-flex", alignItems: "center", gap: "var(--space-2)" }}>
            <input type="checkbox" checked={onlyRun} onChange={e => setOnlyRun(e.target.checked)} />
            Show only this run
          </label>
        )}
      </div>
      {verifyError && <div role="alert"><Banner variant="error" message={verifyError} /></div>}
      {verify && (
        <p role="status" style={{ color: verify.valid ? "var(--color-ok)" : "var(--color-bad)", marginBottom: "var(--space-3)", fontWeight: 600 }}>
          {verify.valid ? "Chain valid" : `First broken: seq ${verify.firstBrokenSeq}`}
        </p>
      )}
      {current?.error && <div role="alert"><Banner variant="error" message={current.error} /></div>}
      {!current ? <EmptyState message="Loading audit log" />
        : current.entries.length === 0 ? <EmptyState message={current.error ? "Audit log unavailable" : "No audit entries"} />
        : (
          <div className="table-wrap">
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "var(--font-size-sm)" }}>
              <thead>
                <tr style={{ borderBottom: "1px solid var(--color-border)", textAlign: "left" }}>
                  {HEADINGS.map(h => <th key={h} scope="col" style={cell}>{h}</th>)}
                </tr>
              </thead>
              <tbody>
                {current.entries.map(e => (
                  <tr key={e.seq} style={{ borderBottom: "1px solid var(--color-border)" }}>
                    <td style={cell}>{e.seq}</td>
                    <td style={cell}>{e.actor}</td>
                    <td style={cell}>{e.event}</td>
                    <td style={{ ...cell, fontFamily: "var(--font-mono)" }}>{e.entryHash?.slice(0, 8)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
    </section>
  );
}
