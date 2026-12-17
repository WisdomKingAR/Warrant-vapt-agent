import React from "react";
import { Badge } from "@/shared/ui/Badge";
import type { Finding } from "./types";

const HEADINGS = ["ID", "Title", "Asset", "Severity", "Status"];
const cell: React.CSSProperties = { padding: "var(--space-2)" };
const mono: React.CSSProperties = { ...cell, fontFamily: "var(--font-mono)" };

export function FindingsTable({ findings, onOpen }: { findings: Finding[]; onOpen: (f: Finding) => void }) {
  return (
    <div className="table-wrap">
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "var(--font-size-sm)" }}>
        <thead>
          <tr style={{ borderBottom: "1px solid var(--color-border)", textAlign: "left" }}>
            {HEADINGS.map(h => <th key={h} scope="col" style={cell}>{h}</th>)}
          </tr>
        </thead>
        <tbody>
          {findings.map(f => (
            <tr key={f.findingId} style={{ borderBottom: "1px solid var(--color-border)", color: f.status === "rejected" ? "var(--color-bad)" : "inherit" }}>
              <td style={mono}>{f.findingId}</td>
              <td style={cell}><button type="button" onClick={() => onOpen(f)} aria-label={`Open ${f.title}`} style={{ border: 0, color: "var(--color-accent)", background: "transparent", cursor: "pointer", textAlign: "left", padding: 0, minHeight: 24 }}>{f.title}</button></td>
              <td style={mono}>{f.assetHost}{f.assetPort ? `:${f.assetPort}` : ""}</td>
              <td style={cell}><Badge kind="severity" value={f.severity} /></td>
              <td style={cell}><Badge kind="status" value={f.status} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
