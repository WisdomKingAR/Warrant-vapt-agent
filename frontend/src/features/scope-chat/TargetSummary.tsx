import React from "react";
import Link from "next/link";
import type { Scope } from "./types";

export function TargetSummary({ scope }: { scope: Scope }) {
  return (
    <section className="panel form-stack" aria-labelledby="saved-target-heading">
      <h2 id="saved-target-heading">Saved target</h2>
      <div className="data-wrap">
        <p><strong>Targets</strong></p>
        <ul className="step-list">{scope.targets.map(target => <li key={target}><code>{target}</code></li>)}</ul>
        <p><strong>Never scanned:</strong> {scope.exclusions.length ? scope.exclusions.join(", ") : "Nothing listed"}</p>
        <p><strong>Allowed tools:</strong> {scope.allowedTools.join(", ")}</p>
      </div>
      <p><Link href="/run" className="button-link">Continue to scan</Link></p>
    </section>
  );
}
