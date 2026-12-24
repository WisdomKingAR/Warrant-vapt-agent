// Plain words for the codes the backend sends.
const STOP_REASONS: Record<string, string> = {
  scanComplete: "The scan finished. Every planned step was handled.",
  errorThreshold: "The run stopped because too many attempts failed in a row.",
  backendRestarted: "The backend restarted while this scan was working, so it stopped.",
  analystStopped: "You stopped the run.",
  iterationLimit: "The run reached its maximum number of steps.",
  repeatedProposal: "The run stopped because the planner suggested the same step again.",
  budgetExhausted: "The run used all of its allowed model calls.",
  loopError: "Something went wrong inside the run.",
  importComplete: "The scanner file was imported.",
};

const PROFILES: Record<string, string> = {
  nmapDiscovery: "Find open ports with Nmap",
  nmapServiceDetect: "Identify services with Nmap",
  zapBaseline: "Passive web check with ZAP",
  zapActiveScan: "Active web scan with ZAP",
  niktoDefault: "Web server check with Nikto",
  whatwebIdentify: "Identify technologies with WhatWeb",
  testsslCheck: "Check HTTPS with testssl.sh",
  nucleiScan: "Known problem checks with Nuclei",
};

const BLOCK_REASONS: Record<string, string> = {
  unknownTool: "this tool is not known",
  toolNotAllowed: "your target settings do not allow this tool",
  unknownProfile: "this kind of scan is not known",
  invalidShape: "the request was not valid",
  invalidTarget: "the address was not valid",
  unresolvableHost: "the address could not be found",
  excluded: "you excluded this address",
  outOfScope: "this address is outside your target",
  taintedTarget: "the address came from scan output and not from you",
};

const STEP_STATUS: Record<string, string> = {
  running: "Working now.",
  held: "Waiting for your decision.",
  done: "Done.",
  failed: "This step failed.",
  timedOut: "This step took too long and was ended.",
  denied: "Blocked. This step did not run.",
  rejected: "Rejected. This step did not run.",
};

export const stopText = (code: string) => STOP_REASONS[code] ?? "The planner decided to stop.";
export const profileText = (profile: string, tool: string) => PROFILES[profile] ?? `Run ${tool}`;
export const blockText = (code: string) => BLOCK_REASONS[code] ?? "the safety rules do not allow it";
export const stepStatusText = (status: string) => STEP_STATUS[status] ?? "Not started yet.";
