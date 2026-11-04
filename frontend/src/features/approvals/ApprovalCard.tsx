"use client";
import React, { useState } from "react";
import { Button } from "@/shared/ui/Button";
import { useApprovalToken } from "./ApprovalContext";
import { postDecision } from "./api";
import type { Approval } from "./types";

export function ApprovalCard({ approval, onDecided }: { approval: Approval; onDecided: () => void }) {
  const { token } = useApprovalToken();
  const [reason, setReason] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const canDecide = reason.trim().length > 0;

  async function decide(decision: "approve" | "reject") {
    setLoading(true);
    try {
      await postDecision(approval.approvalId, decision, reason, token);
      setResult(decision === "approve" ? "Approved" : "Rejected");
      onDecided();
    } catch (e) { setResult(`Error: ${String(e)}`); }
    finally { setLoading(false); }
  }

  return (
    <div style={{ border: "1px solid var(--color-border)", borderRadius: "var(--radius)", padding: "var(--space-4)", marginBottom: "var(--space-3)" }}>
      <div style={{ display: "flex", gap: "var(--space-3)", marginBottom: "var(--space-3)" }}>
        <strong>{approval.tool}</strong>
        <span style={{ color: "var(--color-text-muted)" }}>{approval.profile}</span>
        <code style={{ fontFamily: "var(--font-mono)", fontSize: "var(--font-size-sm)" }}>{approval.target}</code>
      </div>
      {result ? (
        <p style={{ color: result.startsWith("Error") ? "var(--color-bad)" : "var(--color-ok)", fontWeight: 600 }}>{result}</p>
      ) : (
        <>
          <textarea value={reason} onChange={e => setReason(e.target.value)} placeholder="Reason required" rows={2}
            style={{ width: "100%", padding: "var(--space-2)", border: "1px solid var(--color-border)", borderRadius: "var(--radius)", marginBottom: "var(--space-3)", fontFamily: "var(--font-sans)", resize: "vertical" }} />
          <div style={{ display: "flex", gap: "var(--space-3)" }}>
            <Button variant="primary" disabled={!canDecide || loading} loading={loading} onClick={() => decide("approve")}>Approve</Button>
            <Button variant="danger" disabled={!canDecide || loading} loading={loading} onClick={() => decide("reject")}>Reject</Button>
          </div>
        </>
      )}
    </div>
  );
}

