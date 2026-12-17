"use client";
import React, { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { useRun } from "@/app/providers";
import { Badge } from "@/shared/ui/Badge";
import { getRunMode, getScope } from "./api";
import type { Scope } from "./types";

/** What Warrant may touch right now. Shows nothing until the backend confirms it. */
export function WarrantCard() {
  const { scopeId, runId } = useRun();
  // The backend reuses one scope id, so also reload when you move screens or the run changes.
  const pathname = usePathname();
  const [scope, setScope] = useState<Scope | null>(null);
  const [run, setRun] = useState<{ runId: string; mode: string } | null>(null);

  useEffect(() => {
    if (!scopeId) return;
    let active = true;
    getScope(scopeId).then(s => { if (active) setScope(s); }).catch(() => { if (active) setScope(null); });
    return () => { active = false; };
  }, [scopeId, runId, pathname]);

  useEffect(() => {
    if (!runId) return;
    let active = true;
    getRunMode(runId).then(r => { if (active) setRun(r); }).catch(() => { if (active) setRun(null); });
    return () => { active = false; };
  }, [runId, pathname]);

  const shown = scope && scope.scopeId === scopeId ? scope : null;
  const mode = run && run.runId === runId ? run.mode : null;
  if (!shown && !mode) return null;
  return (
    <section className="warrant-card" aria-label="Allowed target">
      {shown ? (
        <>
          <p>Allowed to scan</p>
          {shown.targets.map(t => <code key={t}>{t}</code>)}
          <p className="rail-muted">With {shown.allowedTools.join(", ")}</p>
        </>
      ) : <p className="rail-muted">Target not loaded</p>}
      {mode && <Badge kind="mode" value={mode} />}
    </section>
  );
}
