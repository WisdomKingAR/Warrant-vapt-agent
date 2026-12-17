"use client";
import React from "react";
import { Drawer } from "@/shared/ui/Drawer";
import { CodeBlock } from "@/shared/ui/CodeBlock";
import { DebateSection } from "./DebateSection";
import type { Finding } from "./types";

export function EvidenceDrawer({ finding, open, onClose }: { finding: Finding | null; open: boolean; onClose: () => void }) {
  if (!finding) return null;
  return (
    <Drawer open={open} onClose={onClose} title={finding.title}>
      <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-5)" }}>
        <section>
          <h4 style={{ fontSize: "var(--font-size-sm)", color: "var(--color-text-muted)", marginBottom: "var(--space-2)" }}>Observation</h4>
          <p>{finding.observation ?? "No observation recorded."}</p>
        </section>

        {(finding.evidence ?? []).map(ev => (
          <section key={ev.evidenceId}>
            <h4 style={{ fontSize: "var(--font-size-sm)", color: "var(--color-text-muted)", marginBottom: "var(--space-2)" }}>Evidence</h4>
            <CodeBlock text={ev.excerpt} label={ev.evidenceId} copyable />
            <p style={{ fontSize: "var(--font-size-sm)", color: "var(--color-text-muted)", marginTop: "var(--space-1)" }}>
              <strong>rawRef:</strong> {ev.rawRef} · <strong>sha256:</strong> <code>{ev.sha256.slice(0, 12)}&hellip;</code>
            </p>
          </section>
        ))}

        {finding.aiInference && (
          <section style={{ borderLeft: "3px solid var(--color-accent)", paddingLeft: "var(--space-3)" }}>
            <h4 style={{ fontSize: "var(--font-size-sm)", color: "var(--color-accent)", marginBottom: "var(--space-2)" }}>AI inference</h4>
            <pre style={{ fontFamily: "var(--font-mono)", fontSize: "var(--font-size-sm)", whiteSpace: "pre-wrap" }}>
              {JSON.stringify(finding.aiInference, null, 2)}
            </pre>
          </section>
        )}

        {["high", "critical"].includes(finding.severity) && finding.status !== "rejected" && (
          <DebateSection findingId={finding.findingId} />
        )}
      </div>
    </Drawer>
  );
}
