"""ScopeRegistry, docs/12 step 2.3. Threats in docs/07 section 3.

Rules, in order:
1. The target is parsed as an IP address or a CIDR range, else it is treated as
   a hostname and resolved. Every resolved address must be in scope.
2. Inclusions come from CIDR ranges and exact addresses. Exclusions beat
   inclusions, whatever shape the exclusion is.
3. The default resolver uses the OS. Tests inject a stub resolver so no test
   ever contacts an external host.

This registry enforces what the analyst registered. It cannot know whether the
registration itself was authorized; that limitation is stated in docs/07.
"""

import ipaddress
import json
import socket
import sqlite3

from app.features.audit.api import record_entry
from app.shared.clock import utc_now_string
from app.shared.ids import make_id

Resolver = object


def _default_resolver(hostname: str) -> list:
    answers = socket.getaddrinfo(hostname, None)
    uniq: list = []
    for answer in answers:
        ip = answer[4][0]
        if ip not in uniq:
            uniq.append(ip)
    return uniq


def register_scope(
    conn: sqlite3.Connection,
    *,
    targets: list,
    exclusions: list,
    assetImpact: dict,
    allowedTools: list,
    rateLimits: dict,
    actor: str,
) -> dict:
    if not targets:
        raise ValueError("scope needs at least one target")
    target_list = list(targets)
    exclusion_list = list(exclusions)
    # Real CIDR math, validated here so a wrong scope fails early.
    for entry in target_list + exclusion_list:
        ipaddress.ip_network(entry, strict=False)
    scope_id = make_id("S", 1)  # single scope in P0, widened later if needed
    row = conn.execute("SELECT COUNT(*) AS n FROM scopes").fetchone()
    if row["n"]:
        existing = conn.execute("SELECT scopeId FROM scopes LIMIT 1").fetchone()
        scope_id = existing["scopeId"]
        conn.execute(
            "UPDATE scopes SET targets = ?, exclusions = ?, assetImpact = ?, "
            "allowedTools = ?, rateLimits = ?, createdAt = ? WHERE scopeId = ?",
            (json.dumps(target_list), json.dumps(exclusion_list),
             json.dumps(assetImpact), json.dumps(allowedTools),
             json.dumps(rateLimits), utc_now_string(), scope_id),
        )
    else:
        conn.execute(
            "INSERT INTO scopes (scopeId, targets, exclusions, assetImpact, "
            "allowedTools, rateLimits, createdAt) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (scope_id, json.dumps(target_list), json.dumps(exclusion_list),
             json.dumps(assetImpact), json.dumps(allowedTools),
             json.dumps(rateLimits), utc_now_string()),
        )
    conn.commit()
    record_entry(conn, actor=actor, event="scopeRegistered",
                 payload={"scopeId": scope_id})
    return scope_record(conn, scope_id)


def scope_record(conn: sqlite3.Connection, scope_id: str) -> dict:
    row = conn.execute("SELECT * FROM scopes WHERE scopeId = ?", (scope_id,)).fetchone()
    if not row:
        raise LookupError(f"no scope {scope_id}")
    return {
        "scopeId": row["scopeId"],
        "targets": json.loads(row["targets"]),
        "exclusions": json.loads(row["exclusions"]),
        "assetImpact": json.loads(row["assetImpact"]),
        "allowedTools": json.loads(row["allowedTools"]),
        "rateLimits": json.loads(row["rateLimits"]),
        "createdAt": row["createdAt"],
    }


def get_scope(conn: sqlite3.Connection, scope_id: str) -> dict:
    return scope_record(conn, scope_id)


def _in_scope_networks(scope: dict) -> list:
    return [ipaddress.ip_network(t, strict=False) for t in scope["targets"]]


def _excluded_networks(scope: dict) -> list:
    return [ipaddress.ip_network(e, strict=False) for e in scope["exclusions"]]


def _contained(addresses: list, networks: list) -> bool:
    return all(
        any(ipaddress.ip_address(a) in net for net in networks) for a in addresses
    )


def check_target(
    conn: sqlite3.Connection,
    scope_id: str,
    target: str,
    resolver=_default_resolver,
) -> dict:
    """ALLOW or DENY for one target. DENY is final for that target."""
    scope = scope_record(conn, scope_id)
    include_nets = _in_scope_networks(scope)
    exclude_nets = _excluded_networks(scope)
    try:
        addresses = [str(ipaddress.ip_address(target))]
        is_literal = True
    except ValueError:
        addresses = [str(a) for a in resolver(target)]
        is_literal = False

    resolved = addresses if is_literal else addresses
    if any(ipaddress.ip_address(a) in net for a in resolved for net in exclude_nets):
        return {"decision": "DENY", "decisionReason": "excluded",
                "resolvedAddresses": resolved}
    if not _contained(resolved, include_nets):
        return {"decision": "DENY", "decisionReason": "outOfScope",
                "resolvedAddresses": resolved}
    return {"decision": "ALLOW", "decisionReason": "inScope",
            "resolvedAddresses": resolved}
