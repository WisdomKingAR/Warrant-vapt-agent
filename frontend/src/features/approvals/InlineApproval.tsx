"use client";
import React, { useCallback, useEffect, useState } from "react";
import { WarrantApiError, errorMessage } from "@/shared/api/client";
import { Banner } from "@/shared/ui/Banner";
import { Button } from "@/shared/ui/Button";
import { ApprovalCard } from "./ApprovalCard";
import { useApprovalToken } from "./ApprovalContext";
import { getApprovals, postDecision, postResume } from "./api";
import { TokenEntry } from "./TokenEntry";
import type { Approval } from "./types";

type Phase = "idle" | "saving" | "resuming" | "stuck";

export function InlineApproval({ runId, onDone }: { runId: string; onDone: () => void }) {
  const { token, setToken } = useApprovalToken();
  const [waiting, setWaiting] = useState<Approval[] | null>(null);
  const [reason, setReason] = useState("");
  const [phase, setPhase] = useState<Phase>("idle");
  const [error, setError] = useState<string | null>(null);
  const [badToken, setBadToken] = useState(false);

  const load = useCallback(() => getApprovals()
    .then(r => { setWaiting(r.approvals.filter(a => a.runId === runId && a.decision === null)); setError(null); })
    .catch(e => setError(`Could not load the step that needs approval. ${errorMessage(e)}`)), [runId]);

  useEffect(() => { void load(); }, [load]);

  async function resume() {
    setPhase("resuming"); setError(null);
    try { await postResume(runId); onDone(); }
    catch (e) {
      setPhase("stuck");
      setError(`The run could not continue. ${errorMessage(e)}`);
    }
  }

  async function decide(approvalId: string, decision: "approve" | "reject") {
    setPhase("saving"); setError(null); setBadToken(false);
    try { await postDecision(approvalId, decision, reason.trim(), token); }
    catch (e) {
      setPhase("idle");
      if (e instanceof WarrantApiError && e.status === 401) { setToken(""); setBadToken(true); }
      else {
        // It may already be decided, so reload what is really still waiting.
        await load();
        setError(`Your decision could not be saved. ${errorMessage(e)}`);
      }
      return;
    }
    await resume();
  }

  const next = waiting?.[0];
  // Nothing left to decide but the run is still paused, so only continuing is needed.
  const canContinue = phase === "stuck" || (phase === "idle" && waiting !== null && !next);

  return (
    <section aria-label="Your decision" style={{ marginTop: "var(--space-4)" }}>
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}
      {phase === "resuming" ? <p role="status">Decision saved. The run is continuing. This can take a few minutes.</p>
        : canContinue ? (
          <div className="form-stack" style={{ maxWidth: 560 }}>
            <p>Your decision is saved. Continue the run when you are ready.</p>
            <Button variant="primary" onClick={() => void resume()}>Continue run</Button>
          </div>
        ) : next ? (
          token
            ? <ApprovalCard approval={next} reason={reason} onReason={setReason} busy={phase === "saving"}
                onDecide={d => void decide(next.approvalId, d)} />
            : <TokenEntry rejected={badToken} />
        ) : error ? <Button variant="secondary" onClick={() => void load()}>Try again</Button>
          : <p role="status">Loading the step that needs approval</p>}
    </section>
  );
}
