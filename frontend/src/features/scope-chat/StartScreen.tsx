"use client";
import React from "react";
import Link from "next/link";
import { Badge } from "@/shared/ui/Badge";
import { Banner } from "@/shared/ui/Banner";
import { Button } from "@/shared/ui/Button";
import { useStartDemo } from "./useStartDemo";

const PLAN = [
  { title: "Find open ports", tool: "Nmap", asks: false },
  { title: "Check the website without attacking", tool: "ZAP passive", asks: false },
  { title: "Send test attacks", tool: "ZAP active", asks: true },
];

export function StartScreen() {
  const { start, loading, error, ready } = useStartDemo();

  return (
    <div className="hero">
      <div className="page-stack">
        <div>
          <h1>Security scans that ask before they attack</h1>
          <p className="muted">
            Name your target. Warrant runs the safe checks itself and waits for your permission before the rest.
          </p>
        </div>
        {error && <div role="alert"><Banner variant="error" message={error} /></div>}
        <div className="action-row">
          <Button variant="primary" loading={loading} disabled={!ready} onClick={start}>Try the demo</Button>
          <Link href="/scope" className="button-link">Scan my own lab target</Link>
        </div>
        <p className="muted small" role="status">
          {loading ? "Starting the demo." : "The demo replays recorded scan results. The steps are picked by fixed rules. Nothing on your network is scanned."}
        </p>
      </div>
      <section className="doc" aria-labelledby="demo-plan">
        <h2 id="demo-plan">What happens in the demo</h2>
        <ol>
          {PLAN.map(step => (
            <li key={step.title} className={step.asks ? "plan-row asks" : "plan-row"}>
              <div><strong>{step.title}</strong><p className="muted small">{step.tool}</p></div>
              <Badge kind="gate" value={step.asks ? "asks you" : "runs"} />
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}
