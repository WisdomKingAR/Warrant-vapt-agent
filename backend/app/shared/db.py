"""SQLite schema and connection, docs/12 step 2.1.

The table list is the state list in docs/02 section 5. Times are ISO 8601 UTC
strings from app.shared.clock. JSON shaped fields are stored as TEXT holding
JSON and are small, capped drafts; their shape follows docs/06 as features
adopt them.

Raw tool output is NOT stored here. Files are written by adapters later, and
this schema only points at them by path and hash.
"""

import sqlite3
from pathlib import Path

TABLE_NAMES = [
    "scopes",
    "runs",
    "actions",
    "rawOutputs",
    "findings",
    "evidence",
    "approvals",
    "auditEntries",
    "llmCalls",
    "debateResults",
    "nvdCache",
]

_SCHEMA = {
    "scopes": """
        CREATE TABLE IF NOT EXISTS scopes (
            scopeId      TEXT PRIMARY KEY,
            targets      TEXT NOT NULL,
            exclusions   TEXT NOT NULL DEFAULT '[]',
            assetImpact  TEXT NOT NULL DEFAULT '{}',
            allowedTools TEXT NOT NULL DEFAULT '[]',
            rateLimits   TEXT NOT NULL DEFAULT '{}',
            createdAt    TEXT NOT NULL
        )
    """,
    "runs": """
        CREATE TABLE IF NOT EXISTS runs (
            runId      TEXT PRIMARY KEY,
            scopeId    TEXT NOT NULL,
            request    TEXT NOT NULL,
            mode       TEXT NOT NULL CHECK (mode IN ('LIVE', 'REPLAY', 'IMPORT')),
            status     TEXT NOT NULL,
            stopReason TEXT,
            startedAt  TEXT NOT NULL,
            endedAt    TEXT
        )
    """,
    "actions": """
        CREATE TABLE IF NOT EXISTS actions (
            actionId     TEXT PRIMARY KEY,
            runId        TEXT NOT NULL,
            tool         TEXT NOT NULL,
            target       TEXT NOT NULL,
            profile      TEXT NOT NULL,
            parameters   TEXT NOT NULL DEFAULT '{}',
            actionHash   TEXT NOT NULL,
            gateDecision TEXT,
            gateReason   TEXT,
            status       TEXT,
            startedAt    TEXT,
            endedAt      TEXT,
            error        TEXT
        )
    """,
    "rawOutputs": """
        CREATE TABLE IF NOT EXISTS rawOutputs (
            rawOutputId TEXT PRIMARY KEY,
            runId       TEXT NOT NULL,
            tool        TEXT NOT NULL,
            filePath    TEXT NOT NULL,
            sha256      TEXT NOT NULL,
            capturedAt  TEXT NOT NULL
        )
    """,
    "findings": """
        CREATE TABLE IF NOT EXISTS findings (
            findingId       TEXT PRIMARY KEY,
            runId           TEXT NOT NULL,
            title           TEXT NOT NULL,
            description     TEXT NOT NULL DEFAULT '',
            assetHost       TEXT NOT NULL,
            assetPort       INTEGER,
            assetProtocol   TEXT,
            assetUrl        TEXT,
            assetParameter  TEXT,
            sources         TEXT NOT NULL DEFAULT '[]',
            cwe             TEXT NOT NULL DEFAULT '[]',
            cve             TEXT NOT NULL DEFAULT '[]',
            cvssOrigin      TEXT,
            cvssScore       REAL,
            cvssVector      TEXT,
            severity        TEXT NOT NULL,
            riskFactors     TEXT NOT NULL DEFAULT '{}',
            priorityScore   REAL,
            status          TEXT NOT NULL DEFAULT 'suspected'
                            CHECK (status IN ('suspected', 'confirmed', 'rejected')),
            rejectionReason TEXT,
            observation     TEXT,
            aiInference     TEXT,
            standards       TEXT,
            dedupeKey       TEXT,
            mergedFrom      TEXT NOT NULL DEFAULT '[]',
            firstSeen       TEXT NOT NULL,
            lastSeen        TEXT NOT NULL
        )
    """,
    "evidence": """
        CREATE TABLE IF NOT EXISTS evidence (
            evidenceId TEXT PRIMARY KEY,
            findingId  TEXT NOT NULL REFERENCES findings(findingId),
            runId      TEXT NOT NULL,
            tool       TEXT NOT NULL,
            rawRef     TEXT NOT NULL,
            excerpt    TEXT NOT NULL,
            capturedAt TEXT NOT NULL,
            sha256     TEXT NOT NULL
        )
    """,
    "approvals": """
        CREATE TABLE IF NOT EXISTS approvals (
            approvalId  TEXT PRIMARY KEY,
            runId       TEXT NOT NULL,
            actionId    TEXT NOT NULL,
            tool        TEXT NOT NULL,
            target      TEXT NOT NULL,
            profile     TEXT NOT NULL,
            actionHash  TEXT NOT NULL,
            decision    TEXT,
            approver    TEXT,
            reason      TEXT,
            requestedAt TEXT NOT NULL,
            decidedAt   TEXT
        )
    """,
    "auditEntries": """
        CREATE TABLE IF NOT EXISTS auditEntries (
            seq          INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp    TEXT NOT NULL,
            actor        TEXT NOT NULL,
            event        TEXT NOT NULL,
            payloadHash  TEXT NOT NULL,
            previousHash TEXT NOT NULL,
            entryHash    TEXT NOT NULL
        )
    """,
    "llmCalls": """
        CREATE TABLE IF NOT EXISTS llmCalls (
            llmCallId        TEXT PRIMARY KEY,
            runId            TEXT,
            role             TEXT NOT NULL,
            model            TEXT NOT NULL,
            cacheKey         TEXT,
            label            TEXT NOT NULL CHECK (label IN ('LIVE', 'REPLAY')),
            promptTokens     INTEGER,
            completionTokens INTEGER,
            timestamp        TEXT NOT NULL
        )
    """,
    "debateResults": """
        CREATE TABLE IF NOT EXISTS debateResults (
            debateResultId TEXT PRIMARY KEY,
            findingId      TEXT NOT NULL UNIQUE REFERENCES findings(findingId),
            result         TEXT NOT NULL,
            createdAt      TEXT NOT NULL
        )
    """,
    "nvdCache": """
        CREATE TABLE IF NOT EXISTS nvdCache (
            cveId     TEXT PRIMARY KEY,
            response  TEXT NOT NULL,
            fetchedAt TEXT NOT NULL
        )
    """,
}


def connect(path: Path) -> sqlite3.Connection:
    """Open a sqlite connection with row access by name and foreign keys on."""
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables(conn: sqlite3.Connection) -> None:
    """Create every table if it does not exist. Safe to call again."""
    for name in TABLE_NAMES:
        conn.execute(_SCHEMA[name])
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(findings)")}
    for name, sql_type in {
        "nvdCvssScore": "REAL",
        "nvdDescription": "TEXT",
        "evidenceNotes": "TEXT",
    }.items():
        if name not in columns:
            conn.execute(f"ALTER TABLE findings ADD COLUMN {name} {sql_type}")
    # Columns added after the first release. Existing warrant.db files keep their data.
    for table, wanted in {
        "actions": {"rationale": "TEXT", "basedOn": "TEXT", "expectedEvidence": "TEXT"},
        "runs": {"stopDetail": "TEXT"},
    }.items():
        existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
        for name, sql_type in wanted.items():
            if name not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}")
    conn.commit()

import os as _os

_DEFAULT_DB = Path(__file__).parents[3] / "warrant.db"


def get_conn() -> sqlite3.Connection:
    """Return a connection to the configured DB (env DB_PATH, default warrant.db).

    Convenience wrapper used by all feature routers so they do not need to
    carry the path through the call stack.
    """
    path = Path(_os.environ.get("DB_PATH", str(_DEFAULT_DB)))
    conn = connect(path)
    create_tables(conn)
    return conn


