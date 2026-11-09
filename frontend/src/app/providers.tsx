"use client";
import React, { createContext, useContext, useEffect, useState } from "react";

// The scope id and run id are not secrets. They are kept in sessionStorage so that
// a page reload or a plain link does not make the registered scope disappear.
// Tokens (the human approval token) are never stored here.
const STORAGE_KEY = "warrant.session";

interface RunContextValue {
  runId: string | null;
  setRunId: (id: string | null) => void;
  mode: string;
  setMode: (m: string) => void;
  connected: boolean;
  setConnected: (c: boolean) => void;
  scopeId: string;
  setScopeId: (s: string) => void;
  /** True once saved values were read back. Wait for it before restoring state. */
  restored: boolean;
}

const RunContext = createContext<RunContextValue>({
  runId: null, setRunId: () => { },
  mode: "REPLAY", setMode: () => { },
  connected: false, setConnected: () => { },
  scopeId: "", setScopeId: () => { },
  restored: false,
});

export function RunProvider({ children }: { children: React.ReactNode }) {
  const [runId, setRunId] = useState<string | null>(null);
  const [mode, setMode] = useState("REPLAY");
  const [connected, setConnected] = useState(false);
  const [scopeId, setScopeId] = useState<string>("");
  const [restored, setRestored] = useState(false);

  // Read saved values after the first render so server and browser markup match.
  // The state is set from a timer callback, not directly in the effect body.
  useEffect(() => {
    const timer = window.setTimeout(() => {
      try {
        const raw = window.sessionStorage.getItem(STORAGE_KEY);
        if (raw) {
          const saved = JSON.parse(raw) as { scopeId?: unknown; runId?: unknown };
          if (typeof saved.scopeId === "string") setScopeId(saved.scopeId);
          if (typeof saved.runId === "string") setRunId(saved.runId);
        }
      } catch { /* storage blocked or corrupt: start empty */ }
      setRestored(true);
    }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (!restored) return;
    try { window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ scopeId, runId })); }
    catch { /* ignore */ }
  }, [restored, scopeId, runId]);

  return (
    <RunContext.Provider value={{ runId, setRunId, mode, setMode, connected, setConnected, scopeId, setScopeId, restored }}>
      {children}
    </RunContext.Provider>
  );
}

export function useRun() { return useContext(RunContext); }

export function useScope() { return useContext(RunContext); }
