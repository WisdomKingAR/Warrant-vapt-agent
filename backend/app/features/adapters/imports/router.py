"""Size limited, scope checked scanner export ingestion."""

import hashlib
import json
from email import policy
from email.parser import BytesParser
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, status

from app.features.adapters.imports.burp import parse_burp
from app.features.adapters.imports.greenbone import parse_greenbone
from app.features.adapters.imports.nessus import parse_nessus
from app.features.evidence.api import check_finding
from app.features.findings.api import store_finding
from app.features.runs.api import create_run
from app.features.scope.api import check_target, scope_record
from app.shared.clock import utc_now_string
from app.shared.db import get_conn
from app.shared.ids import make_id

router = APIRouter(prefix="/import", tags=["imports"])
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
_IMPORT_DIR = Path(__file__).resolve().parents[4] / "data" / "imports"
_PARSERS = {"greenbone": parse_greenbone, "nessus": parse_nessus, "burp": parse_burp}


def _multipart_fields(content_type: str, body: bytes) -> dict[str, tuple[str, bytes]]:
    envelope = (b"Content-Type: " + content_type.encode("ascii")
                + b"\r\nMIME-Version: 1.0\r\n\r\n" + body)
    message = BytesParser(policy=policy.default).parsebytes(envelope)
    if not message.is_multipart():
        raise ValueError("invalidFile")
    fields = {}
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        payload = part.get_payload(decode=True) or b""
        fields[name] = (part.get_filename() or "", payload)
    return fields


@router.post("/{format_name}", status_code=status.HTTP_201_CREATED)
async def import_file(format_name: str, request: Request) -> dict:
    parser = _PARSERS.get(format_name.lower())
    if parser is None:
        raise HTTPException(404, detail={"error": "unsupportedFormat"})
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, detail={"error": "fileTooLarge"})
    chunks = []
    received = 0
    async for chunk in request.stream():
        received += len(chunk)
        if received > MAX_UPLOAD_BYTES:
            raise HTTPException(413, detail={"error": "fileTooLarge"})
        chunks.append(chunk)
    body = b"".join(chunks)
    try:
        fields = _multipart_fields(request.headers.get("content-type", ""), body)
        scope_id = fields["scopeId"][1].decode("utf-8").strip()
        filename, raw_bytes = fields["file"]
        raw = raw_bytes.decode("utf-8-sig")
        if not scope_id or not filename or not raw.strip():
            raise ValueError("invalidFile")
    except (KeyError, UnicodeDecodeError, ValueError) as exc:
        raise HTTPException(400, detail={"error": "invalidFile"}) from exc

    return _ingest(format_name.lower(), parser, scope_id, raw_bytes, raw)


def _ingest(format_name: str, parser, scope_id: str,
            raw_bytes: bytes, raw: str) -> dict:

    conn = get_conn()
    try:
        try:
            scope_record(conn, scope_id)
        except LookupError as exc:
            raise HTTPException(404, detail={"error": "scopeNotFound"}) from exc
        digest = hashlib.sha256(raw_bytes).hexdigest()
        try:
            parsed = parser(raw, "pending", "pending", digest)
        except ValueError as exc:
            raise HTTPException(400, detail={"error": "invalidFile"}) from exc
        run = create_run(conn, scopeId=scope_id,
                         request=f"Import {format_name.lower()} scan file", mode="IMPORT")
        run_id = run["runId"]
        target_dir = _IMPORT_DIR / run_id
        target_dir.mkdir(parents=True, exist_ok=True)
        raw_path = target_dir / f"{format_name.lower()}.xml"
        raw_path.write_bytes(raw_bytes)
        raw_ref = str(raw_path.resolve())
        for item in parsed:
            item["runId"] = run_id
            for evidence in item["evidence"]:
                evidence["runId"] = run_id
                evidence["rawRef"] = raw_ref
        conn.execute(
            "INSERT INTO rawOutputs (rawOutputId, runId, tool, filePath, sha256, capturedAt) VALUES (?, ?, ?, ?, ?, ?)",
            (make_id("W", conn.execute("SELECT COUNT(*) AS n FROM rawOutputs").fetchone()["n"] + 1),
             run_id, format_name.lower(), raw_ref, digest, utc_now_string()),
        )
        imported, rejected = [], []
        for item in parsed:
            host = item["asset"].get("host") or item["asset"].get("url")
            decision = check_target(conn, scope_id, host)
            if decision["decision"] != "ALLOW":
                rejected.append({"host": host, "reason": "outOfScope"})
                continue
            stored = store_finding(conn, item)
            checked = check_finding(
                conn, stored["findingId"],
                inventory=[{"host": host, "port": item["asset"].get("port")}],
            )
            if checked["passed"]:
                imported.append(stored["findingId"])
            else:
                rejected.append({"host": host, "reason": checked["rejectionReason"]})
        conn.execute(
            "UPDATE runs SET status = 'stopped', stopReason = 'importComplete', endedAt = ? WHERE runId = ?",
            (utc_now_string(), run_id),
        )
        conn.commit()
        return {"runId": run_id, "mode": "IMPORT", "imported": imported,
                "rejected": rejected, "total": len(parsed)}
    finally:
        conn.close()
