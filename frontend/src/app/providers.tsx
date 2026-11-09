"use client";
import React, { createContext, useContext, useState } from "react";

interface RunContextValue {
  runId: string | null;
  setRunId: (id: string | null) => void;
  mode: string;
  setMode: (m: string) => void;
  connected: boolean;
  setConnected: (c: boolean) => void;
  scopeId: string;
  setScopeId: (s: string) => void;
}

const RunContext = createContext<RunContextValue>({
  runId: null, setRunId: () => { },
  mode: "REPLAY", setMode: () => { },
  connected: false, setConnected: () => { },
  scopeId: "", setScopeId: () => { },
});

export function RunProvider({ children }: { children: React.ReactNode }) {
  const [runId, setRunId] = useState<string | null>(null);
  const [mode, setMode] = useState("REPLAY");
  const [connected, setConnected] = useState(false);
  const [scopeId, setScopeId] = useState<string>("");
  return (
    <RunContext.Provider value={{ runId, setRunId, mode, setMode, connected, setConnected, scopeId, setScopeId }}>
      {children}
    </RunContext.Provider>
  );
}

export function useRun() { return useContext(RunContext); }

export function useScope() { return useContext(RunContext); }

