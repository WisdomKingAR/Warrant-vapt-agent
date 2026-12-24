"use client";
import React from "react";
import { Spinner } from "@/shared/ui/Spinner";
import type { Action } from "./types";
import { blockText, profileText, stepStatusText } from "./words";

export function PlanStepCard({ action, step, stopped }: { action: Action; step: number; stopped: boolean }) {
  const failed = action.status === "failed" || action.status === "timedOut";
  // A step that was still waiting when the scan was stopped never ran.
  const unrun = stopped && action.status === "held";
  const state = action.status === "done" ? "done" : action.status === "held" && !stopped ? "held" : "";
  return (
    <li className={state}>
      <span className="log-num">{step}</span>
      <div>
        <div className="log-head">
          <h2>{profileText(action.profile, action.tool)}</h2>
          <span className="muted small">{action.status === "running" && !stopped && <><Spinner size={12} /> </>}{unrun ? "Not run. The scan was stopped." : stepStatusText(action.status)}</span>
        </div>
        <p className="small"><code>{action.target}</code></p>
        {action.rationale && <p>{action.rationale}</p>}
        {action.expectedEvidence && <p className="muted small">Looking for: {action.expectedEvidence}</p>}
        {action.gateDecision === "DENY" && action.gateReason && <p className="step-bad">Blocked because {blockText(action.gateReason)}.</p>}
        {action.error && (failed || action.status === "done") && <p className="step-bad">{action.error}</p>}
      </div>
    </li>
  );
}
