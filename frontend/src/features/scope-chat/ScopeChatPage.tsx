"use client";
import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Banner } from "@/shared/ui/Banner";
import { useScopeChat } from "./useScopeChat";
import { CheckTarget } from "./CheckTarget";
import { AllowSummary } from "./AllowSummary";
import { DescribeScan } from "./DescribeScan";
import { YourApps } from "./YourApps";

const TOOLS = [
  { id: "nmap", name: "Nmap", help: "Finds open ports and the services behind them." },
  { id: "zap", name: "ZAP", help: "Looks for common weaknesses in websites." },
  { id: "nikto", name: "Nikto", help: "Checks a web server for known problems. Asks you first." },
  { id: "whatweb", name: "WhatWeb", help: "Names the software a website is built with." },
  { id: "testssl", name: "testssl.sh", help: "Checks HTTPS settings and certificates. Only runs on https addresses." },
  { id: "nuclei", name: "Nuclei", help: "Tries thousands of known problem checks. Asks you first." },
];
const JUICE_SHOP = "http://localhost:3001";

const lines = (text: string) => text.split("\n").map(x => x.trim()).filter(Boolean);

export function ScopeChatPage() {
  const { scope, restoring, checkResult, loading, error, submit, check } = useScopeChat();
  const [targets, setTargets] = useState("");
  const [exclusions, setExclusions] = useState("");
  const [allowedTools, setAllowedTools] = useState<string[]>(["nmap", "zap"]);

  const router = useRouter();
  const [filledFrom, setFilledFrom] = useState("");

  if (scope && filledFrom !== scope.createdAt) {
    setFilledFrom(scope.createdAt);
    if (!targets && !exclusions) {
      setTargets(scope.targets.join("\n"));
      setExclusions(scope.exclusions.join("\n"));
      setAllowedTools(scope.allowedTools);
    }
  }
  const same = (a: string[], b: string[]) => a.join("\n") === b.join("\n");
  const unchanged = Boolean(scope) && same(lines(targets), scope!.targets)
    && same(lines(exclusions), scope!.exclusions) && same([...allowedTools].sort(), [...scope!.allowedTools].sort());

  async function save() {
    if (await submit(lines(targets), lines(exclusions), allowedTools)) router.push("/run");
  }

  function toggleTool(t: string) {
    setAllowedTools(prev => prev.includes(t) ? prev.filter(x => x !== t) : [...prev, t]);
  }

  return (
    <div className="page-stack">
      <div>
        <h1>What may Warrant scan?</h1>
        <p className="muted">Only machines you own or have permission to test.</p>
      </div>
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}
      {scope && <Banner variant="info" message="A target is already saved. Saving again replaces it." />}
      {restoring && <p className="muted small" role="status">Loading your saved target.</p>}

      <div className="cols">
        <div className="form-stack">
          <YourApps onPick={(found, tools) => { setTargets(found.join("\n")); setAllowedTools(tools); }} />
          <DescribeScan onSuggest={(found, tools) => {
            setTargets(found.join("\n"));
            if (tools.length > 0) setAllowedTools(tools);
          }} />
          <label className="field-label" htmlFor="scope-targets">Targets, one per line</label>
          <p id="scope-targets-help" className="muted small">
            Use an address, a range, a host name, or a web address with a port such as <code>{JUICE_SHOP}</code>.
          </p>
          <textarea id="scope-targets" rows={3} className="text-area" required aria-describedby="scope-targets-help"
            value={targets} onChange={e => setTargets(e.target.value)} placeholder="One address per line" />
          <div>
            <button type="button" className="link-button small" onClick={() => { setTargets(JUICE_SHOP); setAllowedTools(["nmap", "zap"]); }}>
              Use the Juice Shop example
            </button>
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
          <details open={Boolean(exclusions) || undefined}>
            <summary>Addresses to never scan</summary>
            <div className="form-stack">
              <label className="field-label" htmlFor="scope-exclusions">Never scan these, one per line</label>
              <textarea id="scope-exclusions" rows={2} className="text-area" value={exclusions}
                onChange={e => setExclusions(e.target.value)} placeholder="192.0.2.25" />
              {scope && <CheckTarget result={checkResult} loading={loading} onCheck={check} />}
            </div>
          </details>
        </div>
        <AllowSummary targets={lines(targets)} exclusions={lines(exclusions)} tools={allowedTools}
          loading={loading} saved={unchanged} onSave={() => void save()} />
      </div>
    </div>
  );
}
