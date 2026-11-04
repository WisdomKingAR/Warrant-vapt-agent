"use client";
import React, { createContext, useContext, useState } from "react";

interface RunContextValue {
  runId: string | null;
  setRunId: (id: string | null) => void;
  mode: string;
  setMode: (m: string) => void;
  connected: boolean;
  setConnected: (c: boolean) => void;
}

const RunContext = createContext<RunContextValue>({
  runId: null, setRunId: () => { },
  mode: "REPLAY", setMode: () => { },
  connected: false, setConnected: () => { },
});

export function RunProvider({ children }: { children: React.ReactNode }) {
  const [runId, setRunId] = useState<string | null>(null);
  const [mode, setMode] = useState("REPLAY");
  const [connected, setConnected] = useState(false);
  return (
    <RunContext.Provider value={{ runId, setRunId, mode, setMode, connected, setConnected }}>
      {children}
    </RunContext.Provider>
  );
}

export function useRun() { return useContext(RunContext); }

