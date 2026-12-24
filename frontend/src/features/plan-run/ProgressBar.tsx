"use client";
import React, { useEffect, useState } from "react";
import type { Run } from "./types";
import { profileText } from "./words";

const HANDLED = ["done", "failed", "timedOut", "denied", "rejected"];

function span(seconds: number) {
  const minutes = Math.floor(seconds / 60);
  return minutes ? `${minutes} min ${seconds % 60} s` : `${seconds} s`;
}

/** Counts real steps. There is no percentage inside a step, the tools report none. */
export function ProgressBar({ run }: { run: Run }) {
  const total = Math.max(run.plannedSteps?.length ?? 0, run.actions.length);
  const handled = run.actions.filter(a => HANDLED.includes(a.status)).length;
  const problems = run.actions.filter(a => HANDLED.includes(a.status) && a.status !== "done").length;
  const current = run.status === "stopped" ? undefined : run.actions.find(a => a.status === "running" || a.status === "held");
  const running = current?.status === "running";
  const [now, setNow] = useState(() => Date.now());
  // The list grows when Nmap finds another web service. Say so instead of jumping silently.
  const [seen, setSeen] = useState(total);
  const [added, setAdded] = useState(0);
  if (total > seen) { setAdded(total - seen); setSeen(total); }

  useEffect(() => {
    if (!running) return;
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [running]);

  if (!total || run.mode === "IMPORT") return null;

  const limit = current && run.plannedSteps?.find(s => s.profile === current.profile && s.target === current.target)?.limitSeconds;
  const elapsed = running && current?.startedAt ? Math.max(0, Math.round((now - Date.parse(current.startedAt)) / 1000)) : null;
  const headline = current
    ? `Step ${handled + 1} of ${total}. ${profileText(current.profile, current.tool)}.`
    : `${handled} of ${total} steps handled.`;
  const counts = [
    `${handled - problems} done`,
    problems ? `${problems} did not complete` : "",
    current ? (running ? "1 running" : "1 waiting for you") : "",
    `${total - handled - (current ? 1 : 0)} ${run.status === "stopped" ? "not run" : "to go"}`,
  ].filter(Boolean).join(", ");

  return (
    <section className="progress-box" aria-label="Scan progress">
      <p><strong>{headline}</strong></p>
      <progress max={total} value={handled} aria-label={`${handled} of ${total} steps handled`} />
      <p className="muted small">{counts}</p>
      {elapsed !== null && (
        <p className="muted small">
          Running for {span(elapsed)}.{limit ? ` This step can take up to ${Math.round(limit / 60)} min.` : ""}
        </p>
      )}
      {added > 0 && <p className="muted small">Found another web service, added {added} steps.</p>}
    </section>
  );
}
