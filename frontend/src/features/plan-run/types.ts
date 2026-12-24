export interface Run {
  runId: string;
  status: string;
  mode: string;
  scopeId: string;
  request: string;
  startedAt: string;
  stopReason?: string | null;
  /** Why the run stopped, for example the model or tool error behind errorThreshold. */
  stopDetail?: string | null;
  actions: Action[];
  /** Every step this run will try. Grows if another web service is found. */
  plannedSteps?: PlannedStep[];
}
export interface PlannedStep {
  tool: string;
  target: string;
  profile: string;
  limitSeconds: number | null;
}
export interface Action {
  actionId: string;
  tool: string;
  target: string;
  profile: string;
  status: string;
  gateDecision: string;
  gateReason?: string | null;
  /** The planner's reason for this step, kept so the plan stays auditable. */
  rationale?: string | null;
  expectedEvidence?: string | null;
  error?: string | null;
  startedAt?: string;
}
export interface ScopeSummary {
  scopeId: string;
  targets: string[];
  exclusions: string[];
  allowedTools: string[];
}
export interface Readiness {
  llm: { envMode: string; gemini: boolean; openai: boolean; openrouter: boolean; fallbackOrder: string };
  tools: {
    nmap: { found: boolean };
    nikto: { found: boolean };
    zap: { configured: boolean; reachable: boolean; version?: string; problem?: string };
  };
  liveBlockers: string[];
  replayNote: string;
}
