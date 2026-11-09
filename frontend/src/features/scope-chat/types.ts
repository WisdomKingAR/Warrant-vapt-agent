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

