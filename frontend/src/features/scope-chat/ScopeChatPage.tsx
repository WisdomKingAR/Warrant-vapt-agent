"use client";
import React, { useState } from "react";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";
import { useScopeChat } from "./useScopeChat";
import { Banner } from "@/shared/ui/Banner";
import { EmptyState } from "@/shared/ui/EmptyState";
import { Badge } from "@/shared/ui/Badge";

const TOOLS = ["nmap", "zap", "nikto"];

export function ScopeChatPage() {
  const { scope, checkResult, loading, error, submit, check } = useScopeChat();
  const [targets, setTargets] = useState("");
  const [exclusions, setExclusions] = useState("");
  const [allowedTools, setAllowedTools] = useState<string[]>(["nmap"]);
  const [checkTarget, setCheckTarget] = useState("");

  function toggleTool(t: string) {
    setAllowedTools(prev => prev.includes(t) ? prev.filter(x => x !== t) : [...prev, t]);
  }

  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "var(--space-5)" }}>
      <section>
        <h2 style={{ fontSize: "var(--font-size-lg)", marginBottom: "var(--space-4)" }}>Register Scope</h2>
        {error && <Banner variant="error" message={error} />}
        <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)" }}>
          <label style={{ fontWeight: 600 }}>Targets (one per line)</label>
          <textarea value={targets} onChange={e => setTargets(e.target.value)}
            rows={4} style={{ fontFamily: "var(--font-mono)", padding: "var(--space-2)", border: "1px solid var(--color-border)", borderRadius: "var(--radius)", resize: "vertical" }} />
          <label style={{ fontWeight: 600 }}>Exclusions (one per line)</label>
          <textarea value={exclusions} onChange={e => setExclusions(e.target.value)}
            rows={2} style={{ fontFamily: "var(--font-mono)", padding: "var(--space-2)", border: "1px solid var(--color-border)", borderRadius: "var(--radius)", resize: "vertical" }} />
          <label style={{ fontWeight: 600 }}>Allowed tools</label>
          <div style={{ display: "flex", gap: "var(--space-3)" }}>
            {TOOLS.map(t => (
              <label key={t} style={{ display: "flex", alignItems: "center", gap: "var(--space-1)" }}>
                <input type="checkbox" checked={allowedTools.includes(t)} onChange={() => toggleTool(t)} /> {t}
              </label>
            ))}
          </div>
          <Button variant="primary" loading={loading} onClick={() => submit(targets.split("\n").filter(Boolean), exclusions.split("\n").filter(Boolean), allowedTools)}>
            Register scope
          </Button>
        </div>

        {scope && (
          <div style={{ marginTop: "var(--space-5)" }}>
            <h3 style={{ marginBottom: "var(--space-2)" }}>Check target</h3>
            <div style={{ display: "flex", gap: "var(--space-2)" }}>
              <Input label="" value={checkTarget} onChange={setCheckTarget} placeholder="e.g. 192.168.1.1" />
              <Button variant="secondary" onClick={() => check(checkTarget)}>Check</Button>
            </div>
            {checkResult && (
              <div style={{ marginTop: "var(--space-3)", padding: "var(--space-3)", border: "1px solid var(--color-border)", borderRadius: "var(--radius)" }}>
                <Badge kind="gate" value={checkResult.decision} /> {checkResult.reason}
              </div>
            )}
          </div>
        )}
      </section>

      <section>
        <h2 style={{ fontSize: "var(--font-size-lg)", marginBottom: "var(--space-4)" }}>Scope result</h2>
        {!scope ? <EmptyState message="Register a scope to see details." /> : (
          <pre style={{ fontFamily: "var(--font-mono)", fontSize: "var(--font-size-sm)", background: "var(--color-surface)", padding: "var(--space-4)", borderRadius: "var(--radius)", overflow: "auto" }}>
            {JSON.stringify(scope, null, 2)}
          </pre>
        )}
      </section>
    </div>
  );
}

