import React from "react";
import { Badge } from "@/shared/ui/Badge";
import type { Finding } from "./types";

interface Props { findings: Finding[]; selectedId: string | null; onSelect: (id: string) => void; }

export function FindingsList({ findings, selectedId, onSelect }: Props) {
  return (
    <ul className="box" aria-label="Findings">
      {findings.map(f => (
        <li key={f.findingId} className={f.findingId === selectedId ? "finding-row selected" : "finding-row"}>
          <span><Badge kind="severity" value={f.severity} /></span>
          <div>
            <button type="button" className="link-button" aria-current={f.findingId === selectedId}
              onClick={() => onSelect(f.findingId)}>{f.title}</button>
            <p className="finding-meta">
              <span>{f.assetHost}{f.assetPort ? `:${f.assetPort}` : ""}</span>
              <span>{f.findingId}</span>
              <Badge kind="status" value={f.status} />
            </p>
          </div>
        </li>
      ))}
    </ul>
  );
}
