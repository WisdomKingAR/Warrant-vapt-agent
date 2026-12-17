"use client";
import React, { useState } from "react";
import Link from "next/link";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";
import { useScopeChat } from "./useScopeChat";
import { Banner } from "@/shared/ui/Banner";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Badge } from "@/shared/ui/Badge";

const TOOLS = ["nmap", "zap", "nikto"];
const JUICE_SHOP = "http://localhost:3001";

export function ScopeChatPage() {
  const { scope, checkResult, loading, error, submit, check } = useScopeChat();
  const [targets, setTargets] = useState("");
  const [exclusions, setExclusions] = useState("");
  const [allowedTools, setAllowedTools] = useState<string[]>(["nmap", "zap"]);
  const [checkTarget, setCheckTarget] = useState("");

  function toggleTool(t: string) {
    setAllowedTools(prev => prev.includes(t) ? prev.filter(x => x !== t) : [...prev, t]);
  }

  return (
    <div className="screen-grid">
      <section className="screen-column">
        <h1 className="screen-heading">Register an authorized scope</h1>
        {error && <div role="alert"><Banner variant="error" message={error} /></div>}
        <p className="page-note">Targets define where Warrant may act. Exclusions always remain blocked.
          A target can be an address, a range, a host name, or a web address with a port such as <code>{JUICE_SHOP}</code>.
          Scope is decided by host, so the port tells the web tools which service to scan.</p>
        <div className="form-stack">
          <label className="field-label" htmlFor="scope-targets">Targets, one per line</label>
          <textarea value={targets} onChange={e => setTargets(e.target.value)}
            id="scope-targets" rows={4} className="text-area" aria-required="true" placeholder="http://localhost:3001&#10;192.0.2.10" />
          <label className="field-label" htmlFor="scope-exclusions">Exclusions, one per line</label>
          <textarea value={exclusions} onChange={e => setExclusions(e.target.value)}
            id="scope-exclusions" rows={2} className="text-area" placeholder="192.0.2.25" />
          <span className="field-label" id="allowed-tools-label">Allowed tools</span>
          <div style={{ display: "flex", gap: "var(--space-3)" }}>
            {TOOLS.map(t => (
              <label key={t} style={{ display: "flex", alignItems: "center", gap: "var(--space-1)" }}>
                <input type="checkbox" checked={allowedTools.includes(t)} onChange={() => toggleTool(t)} aria-labelledby="allowed-tools-label" /> {t}
              </label>
            ))}
          </div>
          <Button variant="secondary" onClick={() => { setTargets(JUICE_SHOP); setAllowedTools(["nmap", "zap"]); }}>
            Fill in the Juice Shop example
          </Button>
          <Button variant="secondary" onClick={() => { setTargets("192.168.1.1"); setAllowedTools(["nmap", "zap"]); }}>
            Fill in the demo target
          </Button>
          <p className="page-note">Nikto must be installed on this computer before you tick it. Nmap and ZAP are enough for a first test.</p>
          <Button variant="primary" loading={loading} disabled={!targets.trim() || allowedTools.length === 0}
            onClick={() => submit(targets.split("\n").map(x => x.trim()).filter(Boolean), exclusions.split("\n").map(x => x.trim()).filter(Boolean), allowedTools)}>
            Register scope
          </Button>
        </div>

        {scope && (
          <div style={{ marginTop: "var(--space-5)" }}>
            <h2 style={{ marginBottom: "var(--space-2)" }}>Check a target</h2>
            <div style={{ display: "flex", gap: "var(--space-2)" }}>
              <Input label="Target host or URL" value={checkTarget} onChange={setCheckTarget} placeholder="192.0.2.10" />
              <Button variant="secondary" disabled={!checkTarget.trim() || loading} loading={loading} onClick={() => check(checkTarget.trim())}>Check</Button>
            </div>
            {checkResult && (
              <div role="status" style={{ marginTop: "var(--space-3)", padding: "var(--space-3)", border: "1px solid var(--color-border)", borderRadius: "var(--radius)" }}>
                <Badge kind="gate" value={checkResult.decision} /> {checkResult.decisionReason}
                {checkResult.resolvedAddresses?.length ? <p className="page-note">Resolved: {checkResult.resolvedAddresses.join(", ")}</p> : null}
              </div>
            )}
          </div>
        )}
      </section>

      <section className="screen-column" aria-live="polite">
        <h2 className="screen-heading">Scope details</h2>
        {!scope ? <EmptyState message="No scope registered" detail="Register a target list to create a scope and enable the target check." /> : (
          <div style={{ padding: "var(--space-4)", background: "var(--color-surface)", borderRadius: "var(--radius)" }}>
            <p><strong>Scope ID</strong> <code>{scope.scopeId}</code></p>
            <p style={{ marginTop: "var(--space-3)" }}><strong>Targets</strong></p>
            <ul>{scope.targets.map(target => <li key={target}><code>{target}</code></li>)}</ul>
            <p style={{ marginTop: "var(--space-3)" }}><strong>Exclusions</strong></p>
            {scope.exclusions.length ? <ul>{scope.exclusions.map(item => <li key={item}><code>{item}</code></li>)}</ul> : <p>None</p>}
            <p style={{ marginTop: "var(--space-3)" }}><strong>Allowed tools</strong> {scope.allowedTools.join(", ")}</p>
            <p style={{ marginTop: "var(--space-4)" }}>
              <Link href="/run" className="button-link">Next: plan and run →</Link>
            </p>
          </div>
        )}
      </section>
    </div>
  );
}



