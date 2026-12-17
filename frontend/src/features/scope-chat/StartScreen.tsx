"use client";
import React from "react";
import Link from "next/link";
import { Button } from "@/shared/ui/Button";
import { Banner } from "@/shared/ui/Banner";
import { useStartDemo } from "./useStartDemo";

const STEPS = [
  { name: "Target", text: "Say what Warrant may scan." },
  { name: "Scan", text: "Watch it work. Approve or refuse each attacking scan." },
  { name: "Findings", text: "See what it found, with the proof." },
  { name: "Report", text: "Read the summary and the record of what happened." },
];

export function StartScreen() {
  const { start, loading, error, ready } = useStartDemo();

  return (
    <div className="page-stack">
      <h1>Security scans that ask first</h1>
      <p>
        Warrant plans security scans, runs the safe ones itself, and asks you before any attacking scan.
        It only touches targets you listed.
      </p>
      <ol className="step-list">
        {STEPS.map(step => (
          <li key={step.name}><strong>{step.name}.</strong> {step.text}</li>
        ))}
      </ol>
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}
      <div className="action-row">
        <Button variant="primary" loading={loading} disabled={!ready} onClick={start}>Try the demo</Button>
        <Link href="/scope" className="button-link">Scan my own lab target</Link>
      </div>
      <p className="page-note" role="status">
        {loading ? "Starting the demo." : "The demo uses recorded results and a plan scripted by the project team. Nothing on your network is scanned."}
      </p>
    </div>
  );
}
