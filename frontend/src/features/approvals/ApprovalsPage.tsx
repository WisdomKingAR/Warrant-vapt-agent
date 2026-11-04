"use client";
import React, { useState, useEffect } from "react";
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
      <p style={{ marginBottom: "var(--space-3)", color: "var(--color-text-muted)" }}>Enter the human token printed to the backend terminal.</p>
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

  async function load() {
    try { const r = await getApprovals(); setApprovals(r.approvals); }
    catch (e) { setError(String(e)); }
  }

  useEffect(() => { if (token) { load(); const t = setInterval(load, 5000); return () => clearInterval(t); } }, [token]);

  if (!token) return (
    <div>
      <h2 style={{ fontSize: "var(--font-size-lg)", marginBottom: "var(--space-4)" }}>Approvals</h2>
      <TokenEntry />
    </div>
  );

  const pending = approvals.filter(a => a.status === "held");
  return (
    <div>
      <h2 style={{ fontSize: "var(--font-size-lg)", marginBottom: "var(--space-4)" }}>Approvals</h2>
      {error && <Banner variant="error" message={error} />}
      {pending.length === 0 ? <EmptyState message="No held actions." /> : pending.map(a => (
        <ApprovalCard key={a.approvalId} approval={a} onDecided={load} />
      ))}
    </div>
  );
}

