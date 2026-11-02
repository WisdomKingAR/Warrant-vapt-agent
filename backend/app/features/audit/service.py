"""Audit chain mechanics, docs/12 step 2.2, threat model in docs/07 section 3.

Append only, hash chained. Each entry hashes the content of the previous
entry, so editing or deleting any entry makes verify fail from that point.
The chain is content addressed with no secret material, so anyone can
recompute it.

Single writer, single process assumption fixed in docs/02 section 12. Callers
hold one connection and record entries in order.
"""

import json
import sqlite3

from app.shared.clock import utc_now_string
from app.shared.hashing import sha256_hex

GENESIS_PREVIOUS = "GENESIS"


def _canonical_json(payload: dict) -> str:
    """Deterministic JSON text so the same payload always hashes the same."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _entry_hash(seq: int, timestamp: str, actor: str, event: str, payload_hash: str, previous_hash: str) -> str:
    parts = f"{seq}|{timestamp}|{actor}|{event}|{payload_hash}|{previous_hash}"
    return sha256_hex(parts)

def record_entry(conn: sqlite3.Connection, actor: str, event: str, payload: dict) -> dict:
    """Append one entry and return the stored row as a plain dict."""
    next_seq = conn.execute(
        "SELECT COALESCE(MAX(seq), 0) + 1 AS seq FROM auditEntries"
    ).fetchone()["seq"]
    last = conn.execute(
        "SELECT entryHash FROM auditEntries ORDER BY seq DESC LIMIT 1"
    ).fetchone()
    previous_hash = last["entryHash"] if last else GENESIS_PREVIOUS
    timestamp = utc_now_string()
    payload_hash = sha256_hex(_canonical_json(dict(payload)))
    entry_hash = _entry_hash(next_seq, timestamp, actor, event, payload_hash, previous_hash)
    conn.execute(
        "INSERT INTO auditEntries (seq, timestamp, actor, event, payloadHash, previousHash, entryHash) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (next_seq, timestamp, actor, event, payload_hash, previous_hash, entry_hash),
    )
    conn.commit()
    return {
        "seq": next_seq,
        "timestamp": timestamp,
        "actor": actor,
        "event": event,
        "payloadHash": payload_hash,
        "previousHash": previous_hash,
        "entryHash": entry_hash,
    }


def verify_chain(conn: sqlite3.Connection) -> dict:
    """Recompute the whole chain. Returns the docs/06 verify response shape."""
    rows = conn.execute(
        "SELECT seq, timestamp, actor, event, payloadHash, previousHash, entryHash "
        "FROM auditEntries ORDER BY seq ASC"
    ).fetchall()
    expected_previous = GENESIS_PREVIOUS
    for row in rows:
        expected_hash = _entry_hash(
            row["seq"], row["timestamp"], row["actor"], row["event"],
            row["payloadHash"], expected_previous,
        )
        stored_previous = row["previousHash"]
        stored_hash = row["entryHash"]
        if stored_previous != expected_previous or stored_hash != expected_hash:
            return {"valid": False, "firstBrokenSeq": row["seq"]}
        expected_previous = stored_hash
    return {"valid": True, "firstBrokenSeq": None}
