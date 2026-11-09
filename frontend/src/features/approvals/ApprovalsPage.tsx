"use client";
import React, { useState, useEffect, useCallback } from "react";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";
import { Banner } from "@/shared/ui/Banner";
import { EmptyState } from "@/shared/ui/EmptyState";
import { ApprovalCard } from "./ApprovalCard";
import { useApprovalToken } from "./ApprovalContext";
import { getApprovals } from "./api";
import type { Approval } from "./types";

function TokenEntry() {
  const { setToken } = useApprovalToken();
  const [val, setVal] = useState("");
  return (
    <div style={{ maxWidth: 360 }}>
      <p style={{ marginBottom: "var(--space-3)", color: "var(--color-text-muted)" }}>Enter the human approval token printed by the backend. It stays in this browser session.</p>
      <Input label="Human token" value={val} onChange={setVal} type="password" placeholder="Paste token here" />
      <div style={{ marginTop: "var(--space-3)" }}>
        <Button variant="primary" disabled={!val.trim()} onClick={() => setToken(val.trim())}>Submit</Button>
      </div>
    </div>
  );
}

export function ApprovalsPage() {
  const { token } = useApprovalToken();
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try { const r = await getApprovals(); setApprovals(r.approvals); setError(null); }
    catch (e) { setError(`Could not load approval requests. ${String(e)}`); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { if (token) { void load(); const t = setInterval(() => void load(), 5000); return () => clearInterval(t); } }, [token, load]);

  if (!token) return (
    <div>
      <h1 className="screen-heading">Human approvals</h1>
      <p className="page-note">Held actions wait here for a human decision and a reason.</p>
      <TokenEntry />
    </div>
  );

  const pending = approvals.filter(a => a.decision === null);
  return (
    <div>
      <h1 className="screen-heading">Human approvals</h1>
      {error && <div role="alert"><Banner variant="disconnected" message={error} /></div>}
      {loading && approvals.length === 0 ? <EmptyState message="Loading held actions" /> : pending.length === 0 ? <EmptyState message="No actions are waiting" detail="Held actions will appear here when a tool request needs review." /> : pending.map(a => (
        <ApprovalCard key={a.approvalId} approval={a} onDecided={load} />
      ))}
    </div>
  );
}

