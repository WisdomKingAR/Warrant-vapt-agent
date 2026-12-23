"use client";
import React, { useEffect, useState } from "react";
import { errorMessage } from "@/shared/api/client";
import { Banner } from "@/shared/ui/Banner";
import { Button } from "@/shared/ui/Button";
import { CodeBlock } from "@/shared/ui/CodeBlock";
import { getFinding } from "./api";
import { DebateSection } from "./DebateSection";
import { ExplainSection } from "./ExplainSection";
import type { Finding } from "./types";

/** Proof for one finding. Mount it with key={findingId} so it never shows the previous one. */
export function EvidencePanel({ findingId }: { findingId: string }) {
  const [finding, setFinding] = useState<Finding | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    getFinding(findingId)
      .then(f => { if (active) setFinding(f); })
      .catch(e => { if (active) setError(`Could not open finding evidence. ${errorMessage(e)}`); });
    return () => { active = false; };
  }, [findingId, attempt]);

  if (error) return (
    <div role="alert" className="form-stack">
      <Banner variant="error" message={error} />
      <Button variant="secondary" onClick={() => { setError(null); setAttempt(a => a + 1); }}>Try again</Button>
    </div>
  );
  if (!finding) return <p className="muted" role="status">Loading the proof</p>;
  return (
    <div className="box evidence">
      <section>
        <h2>{finding.title}</h2>
      </section>
      <section>
        <h3>Observation</h3>
        <p>{finding.observation ?? "No observation recorded."}</p>
      </section>
      {(finding.evidence ?? []).map(ev => (
        <section key={ev.evidenceId}>
          <h3>Evidence</h3>
          <CodeBlock text={ev.excerpt} label={ev.evidenceId} copyable />
          <p className="muted small">rawRef: {ev.rawRef}</p>
          <p className="muted small">sha256: <code>{ev.sha256.slice(0, 12)}&hellip;</code></p>
        </section>
      ))}
      {finding.aiInference && (
        <section>
          <h3>AI inference</h3>
          <pre className="inference">{JSON.stringify(finding.aiInference, null, 2)}</pre>
        </section>
      )}
      <ExplainSection findingId={finding.findingId} />
      {["high", "critical"].includes(finding.severity) && finding.status !== "rejected" && (
        <DebateSection findingId={finding.findingId} />
      )}
    </div>
  );
}
