"use client";
import React, { useEffect, useState } from "react";
import { getTargets } from "./api";
import type { LocalApp } from "./types";

/** Your own apps. Picking one fills the form. Warrant never starts them. */
export function YourApps({ onPick }: { onPick: (targets: string[], tools: string[]) => void }) {
  const [apps, setApps] = useState<LocalApp[]>([]);
  const [picked, setPicked] = useState<LocalApp | null>(null);

  useEffect(() => {
    getTargets().then(setApps).catch(() => setApps([])); // an older backend has no list
  }, []);

  if (apps.length === 0) return null;

  return (
    <div className="form-stack">
      <p className="field-label">Your apps</p>
      <div className="action-row">
        {apps.map(app => (
          <button key={app.id} type="button" className="link-button small"
            onClick={() => { setPicked(app); onPick(app.targets, app.tools); }}>
            {app.name} ({app.running ? "running" : "not running"})
          </button>
        ))}
      </div>
      {picked && !picked.running && (
        <p className="muted small" role="status">
          {picked.name} is not running. Start it with <code>{picked.start}</code>, then reload this page.
        </p>
      )}
    </div>
  );
}
