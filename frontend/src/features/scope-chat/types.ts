export interface Scope {
  scopeId: string;
  targets: string[];
  exclusions: string[];
  allowedTools: string[];
  assetImpact: Record<string, unknown>;
  createdAt: string;
}
export interface CheckResult {
  target: string;
  decision: "ALLOW" | "DENY";
  decisionReason: string;
  resolvedAddresses?: string[];
}

export interface LocalApp {
  id: string;
  name: string;
  targets: string[];
  tools: string[];
  start: string;
  running: boolean;
}
