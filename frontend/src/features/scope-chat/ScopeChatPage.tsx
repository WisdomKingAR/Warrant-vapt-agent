"use client";
import React, { useState } from "react";
import { Button } from "@/shared/ui/Button";
import { Banner } from "@/shared/ui/Banner";
import { useScopeChat } from "./useScopeChat";
import { CheckTarget } from "./CheckTarget";
import { TargetSummary } from "./TargetSummary";

const TOOLS = [
  { id: "nmap", name: "Nmap", help: "Finds open ports and the services behind them." },
  { id: "zap", name: "ZAP", help: "Looks for common weaknesses in websites." },
  { id: "nikto", name: "Nikto", help: "Checks a web server for known problems. Install it on this computer first." },
];
const JUICE_SHOP = "http://localhost:3001";

const lines = (text: string) => text.split("\n").map(x => x.trim()).filter(Boolean);

export function ScopeChatPage() {
  const { scope, restoring, checkResult, loading, error, submit, check } = useScopeChat();
  const [targets, setTargets] = useState("");
  const [exclusions, setExclusions] = useState("");
  const [allowedTools, setAllowedTools] = useState<string[]>(["nmap", "zap"]);

  function toggleTool(t: string) {
    setAllowedTools(prev => prev.includes(t) ? prev.filter(x => x !== t) : [...prev, t]);
  }

  return (
    <div className="page-stack">
      <h1>Choose your target</h1>
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}
      {scope && <Banner variant="info" message="A target is already saved. Saving again replaces it." />}

      <div className="form-stack">
        <label className="field-label" htmlFor="scope-targets">Targets, one per line</label>
        <p id="scope-targets-help">
          Warrant only scans what you list here. Use an address, a range, a host name, or a web address
          with a port such as <code>{JUICE_SHOP}</code>. List only machines you own or may test.
        </p>
        <textarea id="scope-targets" rows={4} className="text-area" required aria-describedby="scope-targets-help"
          value={targets} onChange={e => setTargets(e.target.value)} placeholder={`${JUICE_SHOP}\n192.0.2.10`} />
        <div>
          <Button variant="secondary" size="sm" onClick={() => { setTargets(JUICE_SHOP); setAllowedTools(["nmap", "zap"]); }}>
            Fill in the Juice Shop example
          </Button>
        </div>
        <fieldset className="choice-group">
          <legend className="field-label">Allowed tools</legend>
          {TOOLS.map(tool => (
            <label key={tool.id} className="choice">
              <input type="checkbox" checked={allowedTools.includes(tool.id)} onChange={() => toggleTool(tool.id)} />
              <span><strong>{tool.name}.</strong> {tool.help}</span>
            </label>
          ))}
        </fieldset>
        <details>
          <summary>Advanced</summary>
          <div className="form-stack">
            <label className="field-label" htmlFor="scope-exclusions">Never scan these, one per line</label>
            <textarea id="scope-exclusions" rows={2} className="text-area" value={exclusions}
              onChange={e => setExclusions(e.target.value)} placeholder="192.0.2.25" />
            {scope && <CheckTarget result={checkResult} loading={loading} onCheck={check} />}
          </div>
        </details>
        <div>
          <Button variant="primary" loading={loading} disabled={!lines(targets).length || allowedTools.length === 0}
            onClick={() => submit(lines(targets), lines(exclusions), allowedTools)}>
            Save target
          </Button>
        </div>
      </div>

      <div aria-live="polite">
        {scope ? <TargetSummary scope={scope} /> : (
          <p className="page-note">{restoring ? "Loading your saved target." : "No target saved yet."}</p>
        )}
      </div>
    </div>
  );
}
