"""Tests for the human only approval queue, docs/12 step 2.5.

Rules under test, docs/06 section 5:
1. A token is generated once per process and printed to the terminal.
2. Only that token decides a held action. Wrong token, unauthorized.
3. An approval covers exactly one action hash. The runner calls matches, and
   an approval fails if the action arguments change.
4. The decision is recorded with actor human and an audit entry.
"""

import pytest

from app.shared.db import connect, create_tables
from app.features.gateway.service import action_hash
from app.features.approvals import service as approvals


@pytest.fixture()
def conn(tmp_path):
    db = connect(tmp_path / "warrant.sqlite3")
    create_tables(db)
    yield db
    db.close()


@pytest.fixture()
def queue(conn):
    q = approvals.ApprovalQueue(conn)
    q.issue_token()
    return q


def enqueue_held_action(queue, *, tool="zap", target="192.0.2.77", profile="zapActiveScan", params=None):
    return queue.create_held(
        runId="R-0001", actionId="A-0001", tool=tool, target=target,
        profile=profile, actionHash=action_hash(tool, target, profile, params or {}),
    )


def test_held_action_never_runs_without_a_decision(queue):
    held = enqueue_held_action(queue)
    # Until a human decides, the run loop sees no authorization at all.
    assert queue.authorization_for(held["approvalId"], held["actionHash"]) is None


def test_wrong_token_is_unauthorized(queue):
    held = enqueue_held_action(queue)
    try:
        queue.decide(held["approvalId"], token="not-the-token", decision="approve", reason="ok")
        raised = False
    except PermissionError:
        raised = True
    assert raised
    assert queue.authorization_for(held["approvalId"], held["actionHash"]) is None


def test_correct_token_approves_and_authorizes_that_action_hash(queue):
    held = enqueue_held_action(queue)
    outcome = queue.decide(held["approvalId"], token=queue.token(), decision="approve", reason="accepted risk")
    assert outcome["decision"] == "approved"
    assert outcome["actor"] == "human"
    grant = queue.authorization_for(held["approvalId"], held["actionHash"])
    assert grant is not None
    assert grant["approvalId"] == held["approvalId"]


def test_required_rule_approval_fails_if_arguments_change(queue):
    held = enqueue_held_action(queue)
    queue.decide(held["approvalId"], token=queue.token(), decision="approve", reason="ok")
    changed = action_hash("zap", "192.0.2.77", "zapActiveScan", {"ports": "80"})
    assert queue.authorization_for(held["approvalId"], changed) is None


def test_reject_cancels_the_action_and_records_the_reason(queue):
    held = enqueue_held_action(queue)
    outcome = queue.decide(held["approvalId"], token=queue.token(), decision="reject", reason="too noisy for this run")
    assert outcome["decision"] == "rejected"
    assert queue.authorization_for(held["approvalId"], held["actionHash"]) is None
    row = conn_row(queue, held["approvalId"])
    assert row["reason"] == "too noisy for this run"


def conn_row(queue, approval_id):
    return queue._row(approval_id)


def test_approve_and_reject_each_write_one_audit_entry(queue):
    held = enqueue_held_action(queue)
    queue.decide(held["approvalId"], token=queue.token(), decision="approve", reason="ok")
    held2 = enqueue_held_action(queue)
    queue.decide(held2["approvalId"], token=queue.token(), decision="reject", reason="no")
    events = [r["event"] for r in queue.iter_audit_events()]
    assert events == ["approvalRequested", "approvalDecided", "approvalRequested", "approvalDecided"]


def test_token_is_not_written_to_the_database(queue):
    held = enqueue_held_action(queue)
    queue.decide(held["approvalId"], token=queue.token(), decision="approve", reason="ok")
    row = queue._row(held["approvalId"])
    # The approvals table has no token column at all; the token lives only in
    # the process constructing the queue (docs/06 section 5 rule 1).
    assert "token" not in row
    all_text = " ".join(str(r) for r in queue._all_rows())
    assert queue.token() not in all_text


def test_pending_queue_lists_only_undecided_actions(queue):
    held1 = enqueue_held_action(queue)
    enqueue_held_action(queue)
    queue.decide(held1["approvalId"], token=queue.token(), decision="approve", reason="ok")
    pending = queue.pending()
    assert len(pending) == 1
    assert pending[0]["decision"] is None
