"use client";
import React, { useEffect, useState } from "react";
import { Drawer } from "@/shared/ui/Drawer";
import { CodeBlock } from "@/shared/ui/CodeBlock";
import { Button } from "@/shared/ui/Button";
import { Banner } from "@/shared/ui/Banner";
import { runDebate } from "./api";
import type { DebateResult } from "./api";
import type { Finding } from "./types";

export function EvidenceDrawer({ finding, open, onClose }: { finding: Finding | null; open: boolean; onClose: () => void }) {
  const [debate, setDebate] = useState<DebateResult | null>(null);
  const [debateLoading, setDebateLoading] = useState(false);
  const [debateError, setDebateError] = useState<string | null>(null);
  useEffect(() => { setDebate(null); setDebateError(null); }, [finding?.findingId]);
  if (!finding) return null;
  const findingId = finding.findingId;
  async function startDebate() {
    setDebateLoading(true); setDebateError(null);
    try { setDebate(await runDebate(findingId)); }
    catch (e) { setDebateError(String(e)); }
    finally { setDebateLoading(false); }
  }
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

        {(["high", "critical"].includes(finding.severity) && finding.status !== "rejected") && (
          <section>
            <h4 style={{ marginBottom: "var(--space-2)" }}>Finding debate</h4>
            <p className="page-note">A one round REPLAY review weighs the claim against possible refutation.</p>
            {!debate && <Button variant="secondary" loading={debateLoading} onClick={startDebate}>Run debate</Button>}
            {debateError && <div role="alert"><Banner variant="error" message={debateError} /></div>}
            {debate && <div aria-live="polite" style={{ display: "grid", gap: "var(--space-3)" }}>
              <p><strong>Final status:</strong> {debate.final.status} <BadgeMode mode={debate.mode} /></p>
              <p><strong>Thesis</strong><br />{debate.thesis.claim}</p>
              <p><strong>Antithesis · {debate.antithesis.verdict}</strong><br />{debate.antithesis.note}</p>
              {debate.final.uncertaintyNote && <p><strong>Uncertainty:</strong> {debate.final.uncertaintyNote}</p>}
            </div>}
          </section>
        )}
      </div>
    </Drawer>
  );
}

function BadgeMode({ mode }: { mode: string }) {
  return <span style={{ marginLeft: "var(--space-2)", color: "var(--color-mode-replay)", fontSize: "var(--font-size-sm)" }}>{mode}</span>;
}

