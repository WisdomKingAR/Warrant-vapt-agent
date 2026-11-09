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
import re
import socket
import sqlite3

from app.features.audit.api import record_entry
from app.shared.clock import utc_now_string
from app.shared.ids import make_id
from app.shared.targets import has_service_part, parse_target, web_url

Resolver = object
_HOSTNAME_LABEL = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def _valid_hostname(hostname: str) -> bool:
    return not (len(hostname) > 253 or not hostname
                or any(not _HOSTNAME_LABEL.fullmatch(label) for label in hostname.split(".")))


def _normalize_scope_entry(entry: str) -> str:
    """Accept an IP, a CIDR, a hostname, host:port, or an http(s) URL.

    Service entries such as http://localhost:3001 are stored as scheme://host[:port].
    Scope decisions use the host only, so the port records which web service the
    analyst means and what the web tools should scan.
    """
    value = entry.strip()
    try:
        return str(ipaddress.ip_network(value, strict=False))
    except ValueError:
        pass
    if has_service_part(value):
        try:
            host = parse_target(value).host
            if _ip_literal(host) is None and not _valid_hostname(host):
                raise ValueError("bad host")
            return web_url(value)
        except ValueError:
            raise ValueError(f"invalid scope target: {entry}") from None
    hostname = value.rstrip(".").lower()
    if not _valid_hostname(hostname):
        raise ValueError(f"invalid scope target: {entry}")
    return hostname


def _ip_literal(host: str):
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        return None


def _entry_host(entry: str) -> str:
    """Host part of a non network entry (hostname, host:port or URL)."""
    try:
        return parse_target(entry).host
    except ValueError:
        return entry


def _is_network(entry: str) -> bool:
    try:
        ipaddress.ip_network(entry, strict=False)
        return True
    except ValueError:
        return False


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
    target_list = [_normalize_scope_entry(entry) for entry in targets]
    exclusion_list = [_normalize_scope_entry(entry) for entry in exclusions]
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


def _networks_for(entries: list) -> list:
    nets = []
    for entry in entries:
        if _is_network(entry):
            nets.append(ipaddress.ip_network(entry, strict=False))
            continue
        literal = _ip_literal(_entry_host(entry))
        if literal:  # a service entry such as http://127.0.0.1:3001
            nets.append(ipaddress.ip_network(literal))
    return nets


def _in_scope_networks(scope: dict) -> list:
    return _networks_for(scope["targets"])


def _excluded_networks(scope: dict) -> list:
    return _networks_for(scope["exclusions"])


def _contained(addresses: list, networks: list) -> bool:
    return bool(addresses) and all(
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
    # Host level check: a URL or host:port is reduced to its host first. A bad
    # string raises ValueError and an unresolvable name raises OSError, which the
    # HTTP router and the gateway both turn into a clean answer.
    # The gateway and run service pass resolver=None, which used to override the
    # default and crash every host name target (only IP targets worked live).
    resolver = resolver or _default_resolver
    host = parse_target(target).host
    normalized_target = host
    literal = _ip_literal(host)
    if literal:
        addresses = [literal]
        is_literal = True
    else:
        addresses = [str(a) for a in resolver(host)]
        is_literal = False

    if not addresses:
        return {"decision": "DENY", "decisionReason": "unresolvableHost",
                "resolvedAddresses": []}

    resolved = addresses if is_literal else addresses
    target_hosts = {_entry_host(entry) for entry in scope["targets"] if not _is_network(entry)}
    excluded_hosts = {_entry_host(entry) for entry in scope["exclusions"] if not _is_network(entry)}
    if any(ipaddress.ip_address(a) in net for a in resolved for net in exclude_nets):
        return {"decision": "DENY", "decisionReason": "excluded",
                "resolvedAddresses": resolved}
    excluded_addresses = set()
    if normalized_target not in excluded_hosts:
        for host in excluded_hosts:
            try:
                excluded_addresses.update(str(address) for address in resolver(host))
            except OSError:
                continue
    if normalized_target in excluded_hosts or set(resolved) & excluded_addresses:
        return {"decision": "DENY", "decisionReason": "excluded",
                "resolvedAddresses": resolved}
    if normalized_target not in target_hosts and not _contained(resolved, include_nets):
        # A tool may report the address a registered hostname resolves to, for
        # example 127.0.0.1 for localhost. That address counts as in scope.
        hostname_addresses: set = set()
        for name in target_hosts:
            if _ip_literal(name):
                continue
            try:
                hostname_addresses.update(str(a) for a in resolver(name))
            except OSError:
                continue
        if not (resolved and set(resolved) <= hostname_addresses):
            return {"decision": "DENY", "decisionReason": "outOfScope",
                    "resolvedAddresses": resolved}
    return {"decision": "ALLOW", "decisionReason": "inScope",
            "resolvedAddresses": resolved}


