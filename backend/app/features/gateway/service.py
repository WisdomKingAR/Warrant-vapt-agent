"""ActionGate and TaintMarker, docs/12 step 2.4, rules in docs/07 section 3.

Decision order, fixed: shape, tool allowed, profile known, target scope
check, taint flag, classification. HOLD for active profiles. DENY is final
for that action and its reason goes back to the planner and into the audit
chain. The planner's own opinion on active or passive is ignored; the table
in docs/05 section 2 decides.

The gate does not enqueue approvals and does not run anything. The run loop
(step 3.1) refuses to execute anything the gate did not ALLOW.
"""

import json
import ipaddress
import re
import sqlite3

from app.features.audit.api import record_entry
from app.features.scope.api import check_target
from app.shared.hashing import sha256_hex
from app.shared.targets import parse_target

# Classification table, docs/05 section 2. niktoDefault is active: it sends
# thousands of requests and crashed the lab target, so the analyst approves it.
PROFILES = {
    "nmap": {"nmapDiscovery": "passive", "nmapServiceDetect": "passive"},
    "zap": {"zapBaseline": "passive", "zapActiveScan": "active"},
    "nikto": {"niktoDefault": "active"},
    "whatweb": {"whatwebIdentify": "passive"},
    "testssl": {"testsslCheck": "passive"},
    "nuclei": {"nucleiScan": "active"},
}

ACTOR = "gateway"
_HOST_CANDIDATE = re.compile(
    r"(?<![\w.-])(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}|"
    r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])|"
    r"(?<![\w:])(?:[0-9a-f]{0,4}:){2,}[0-9a-f:]{0,39}(?![\w:])",
    re.IGNORECASE,
)


class TaintMarker:
    """Remembers strings seen in tool output. Parsed fields carry them."""

    def __init__(self):
        self._values: list = []

    def register(self, value: str) -> None:
        value = str(value)
        if value and value not in self._values:
            self._values.append(value)

    def register_output(self, output) -> None:
        """Register observed strings and exact host tokens from tool output."""
        if isinstance(output, dict):
            for value in output.values():
                self.register_output(value)
        elif isinstance(output, (list, tuple)):
            for value in output:
                self.register_output(value)
        elif isinstance(output, str):
            if len(output) <= 2000:
                self.register(output)
            for match in _HOST_CANDIDATE.finditer(output):
                candidate = match.group(0).rstrip(".")
                try:
                    candidate = str(ipaddress.ip_address(candidate))
                except ValueError:
                    candidate = candidate.lower()
                self.register(candidate)

    def is_tainted(self, text: str) -> bool:
        """Soft flag: the text appears inside (or contains) a tainted string."""
        if not text:
            return False
        return any(value in text or text in value for value in self._values)

    def is_named(self, text: str) -> bool:
        """Exact match: the tool output itself named this string verbatim.

        Naming is the dangerous case. A banner that mentions a host inside an
        approved range is not the same as the analyst approving that host.
        """
        return text in self._values


def action_hash(tool: str, target: str, profile: str, parameters: dict) -> str:
    """Hash of the normalized action. Used for repeats and approvals."""
    normalized = json.dumps(
        {"tool": tool, "target": target, "profile": profile, "parameters": parameters},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    return sha256_hex(normalized)


def _shape_ok(tool: str, target: str, profile: str, parameters: dict) -> bool:
    return (
        isinstance(tool, str) and tool
        and isinstance(target, str) and target
        and isinstance(profile, str) and profile
        and isinstance(parameters, dict)
    )


class ActionGate:
    def __init__(self, conn: sqlite3.Connection, *, scope_id: str, taints: TaintMarker):
        self._conn = conn
        self._scope_id = scope_id
        self._taints = taints

    def observe_tool_output(self, output) -> None:
        self._taints.register_output(output)

    def _audit(self, decision: dict, tool: str, profile: str) -> None:
        record_entry(
            self._conn, actor=ACTOR, event="gateDecision",
            payload={
                "decision": decision["decision"], "reason": decision["reason"],
                "tool": tool, "profile": profile,
                "actionHash": decision.get("actionHash"),
                "flagged": decision.get("flagged", False),
            },
        )

    def _literally_registered(self, target: str) -> bool:
        """True only when the analyst wrote this exact string themselves.

        CIDR containment is deliberately NOT here. A host named verbatim in
        tool output is tool chosen, even when it sits inside an approved
        range; docs/07 says the gate can only use targets the analyst
        registered, and a range entry is not a named host.
        """
        try:
            from app.features.scope.api import scope_record
            scope = scope_record(self._conn, self._scope_id)
        except LookupError:
            return False
        written = list(scope["targets"]) + list(scope["exclusions"])
        try:
            host = parse_target(target).host
        except ValueError:
            host = target
        for entry in written:
            if entry == target or entry == host:
                return True
            try:
                network = ipaddress.ip_network(entry, strict=False)
            except ValueError:
                # hostname, host:port or URL entry: the analyst wrote this host
                try:
                    entry_host = parse_target(entry).host
                except ValueError:
                    entry_host = entry
                if entry_host == host:
                    return True
                continue
            # A single address entry such as 127.0.0.1/32 is the analyst naming
            # that host. A range is not, so range members stay tool chosen.
            if network.num_addresses == 1 and str(network.network_address) == host:
                return True
        return False

    def decide(self, tool: str, target: str, profile: str, parameters: dict, *, resolver=None) -> dict:
        decision = self._decide(tool, target, profile, parameters, resolver=resolver)
        decision["actionHash"] = action_hash(tool, target, profile, parameters)
        self._audit(decision, tool, profile)
        return decision

    def _decide(self, tool: str, target: str, profile: str, parameters: dict, *, resolver) -> dict:
        if not _shape_ok(tool, target, profile, parameters):
            record_entry(self._conn, actor=ACTOR, event="gateDecision",
                         payload={"decision": "DENY", "reason": "invalidShape",
                                  "flagged": False})
            return {"decision": "DENY", "reason": "invalidShape", "flagged": False}

        scope = self._scope()
        if tool not in PROFILES:
            return {"decision": "DENY", "reason": "unknownTool", "flagged": False}
        if tool not in scope["allowedTools"]:
            return {"decision": "DENY", "reason": "toolNotAllowed", "flagged": False}
        if profile not in PROFILES[tool]:
            return {"decision": "DENY", "reason": "unknownProfile", "flagged": False}

        try:
            scope_check = check_target(self._conn, self._scope_id, target, resolver=resolver)
        except ValueError:
            return {"decision": "DENY", "reason": "invalidTarget", "flagged": False}
        except OSError:
            return {"decision": "DENY", "reason": "unresolvableHost", "flagged": False}
        if scope_check["decision"] == "DENY":
            return {"decision": "DENY", "reason": scope_check["decisionReason"], "flagged": False}

        # Exact naming by tool output is the hard control: a named host the
        # analyst never wrote is a proposed new target and is denied.
        try:
            target_host = parse_target(target).host
        except ValueError:
            target_host = target
        named_by_tool = self._taints.is_named(target) or (
            target_host != target and self._taints.is_named(target_host)
        )
        if named_by_tool and not self._literally_registered(target):
            return {"decision": "DENY", "reason": "taintedTarget", "flagged": True}
        flagged = self._taints.is_tainted(target)
        # A registered target may also appear in tool output. Flag it, but never
        # let that skip the approval an active profile needs.
        flagged = flagged or named_by_tool

        category = PROFILES[tool][profile]
        if category == "active":
            return {"decision": "HOLD", "reason": "active action, held for human approval", "flagged": flagged}
        return {
            "decision": "ALLOW",
            "reason": "passive in scope",
            "flagged": flagged,
        }

    def _scope(self) -> dict:
        from app.features.scope.api import scope_record
        return scope_record(self._conn, self._scope_id)


