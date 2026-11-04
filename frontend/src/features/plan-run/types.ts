export interface Run {
  runId: string;
  status: string;
  mode: string;
  scopeId: string;
  request: string;
  startedAt: string;
  stopReason?: string;
  actions: Action[];
}
export interface Action {
  actionId: string;
  tool: string;
  target: string;
  profile: string;
  status: string;
  gateDecision: string;
  error?: string;
  startedAt?: string;
}

