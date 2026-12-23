"use client";
import React, { useState } from "react";
import { errorMessage, WarrantApiError } from "@/shared/api/client";
import { Banner } from "@/shared/ui/Banner";
import { Button } from "@/shared/ui/Button";
import { explainFinding } from "./api";
import type { Explanation } from "./api";

export function ExplainSection({ findingId }: { findingId: string }) {
  const [answer, setAnswer] = useState<Explanation | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function ask() {
    setLoading(true); setError(null);
    try { setAnswer(await explainFinding(findingId)); }
    catch (e) {
      // 503 means no model answer. The demo never has one, so say that plainly.
      setError(e instanceof WarrantApiError && e.status === 503
        ? "No model answered. Explanations need a LIVE scan and a model key."
        : errorMessage(e));
    }
    finally { setLoading(false); }
  }

  return (
    <section>
      <h3>In plain words</h3>
      {!answer && <Button variant="secondary" loading={loading} onClick={ask}>Explain this finding</Button>}
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}
      {answer && (
        <div aria-live="polite">
          <p>{answer.explanation}</p>
          {answer.fix && <p><strong>How to fix it:</strong> {answer.fix}</p>}
          <p className="muted small">Written by AI ({answer.model}, {answer.mode}). Check it before acting on it.</p>
        </div>
      )}
    </section>
  );
}
