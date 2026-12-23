"use client";
import React, { useState } from "react";
import { errorMessage, WarrantApiError } from "@/shared/api/client";
import { Button } from "@/shared/ui/Button";
import { Banner } from "@/shared/ui/Banner";
import { runDebate } from "./api";
import type { DebateResult } from "./api";

// The backend answers 503 when no model answer is available, live or recorded.
const NEEDS_LIVE = "The debate needs LIVE mode with a model set up. There is no recorded answer for this finding.";

export function DebateSection({ findingId }: { findingId: string }) {
  const [debate, setDebate] = useState<DebateResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [needsLive, setNeedsLive] = useState(false);

  async function start() {
    setLoading(true); setError(null); setNeedsLive(false);
    try { setDebate(await runDebate(findingId)); }
    catch (e) {
      if (e instanceof WarrantApiError && e.status === 503) setNeedsLive(true);
      else setError(`Could not run the debate. ${errorMessage(e)}`);
    }
    finally { setLoading(false); }
  }

  return (
    <section>
      <h3>Second AI review</h3>
      <p style={{ marginBottom: "var(--space-2)", fontSize: "var(--font-size-sm)", color: "var(--color-text-muted)" }}>
        A model argues for and against this finding once. It does not change the finding status.
      </p>
      {!debate && <Button variant="secondary" loading={loading} onClick={start}>Run debate</Button>}
      {needsLive && <Banner variant="info" message={NEEDS_LIVE} />}
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}
      {debate && (
        <div aria-live="polite" style={{ display: "grid", gap: "var(--space-3)" }}>
          <p>
            <strong>Debate result:</strong> {debate.final.status}
            <span style={{ marginLeft: "var(--space-2)", fontSize: "var(--font-size-sm)", color: debate.mode === "LIVE" ? "var(--color-mode-live)" : "var(--color-mode-replay)" }}>{debate.mode}</span>
          </p>
          {debate.sameModel && <p className="muted small">One model argued both sides, so treat this as a weak check.</p>}
          <p><strong>For</strong><br />{debate.thesis.claim}</p>
          <p><strong>Against: {debate.antithesis.verdict}</strong><br />{debate.antithesis.note}</p>
          {debate.final.uncertaintyNote && <p><strong>Uncertainty:</strong> {debate.final.uncertaintyNote}</p>}
        </div>
      )}
    </section>
  );
}
