"use client";
import React, { createContext, useContext, useState } from "react";

interface ApprovalContextValue { token: string; setToken: (t: string) => void; }
const ApprovalContext = createContext<ApprovalContextValue>({ token: "", setToken: () => {} });

export function ApprovalProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState("");
  return <ApprovalContext.Provider value={{ token, setToken }}>{children}</ApprovalContext.Provider>;
}

export function useApprovalToken() { return useContext(ApprovalContext); }

