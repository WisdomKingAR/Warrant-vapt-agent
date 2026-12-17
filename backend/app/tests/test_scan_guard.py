"""A running or paused scan must not be pointed at a new target."""

import asyncio

import pytest


@pytest.fixture()
def api(tmp_path, monkeypatch):
    # Imported here because another test module reloads the app modules.
    from app.features.runs import router as runs
    from app.features.runs.service import create_run, stop_run
    from app.features.scope import router as scope
    from app.shared.db import create_tables, get_conn

    monkeypatch.setenv("DB_PATH", str(tmp_path / "guard.sqlite3"))
    conn = get_conn()
    create_tables(conn)
    body = scope.RegisterScopeRequest(targets=["192.168.1.1"], allowedTools=["nmap"])

    def save_target():
        return asyncio.run(scope.create_scope(body))

    save_target()
    yield conn, runs, save_target, create_run, stop_run
    conn.close()


@pytest.mark.parametrize("state", ["running", "held"])
def test_target_cannot_change_while_a_scan_is_active(api, state):
    conn, runs, save_target, create_run, stop_run = api
    run_id = create_run(conn, scopeId="S-0001", request="t", mode="LIVE")["runId"]
    conn.execute("UPDATE runs SET status = ?", (state,))
    conn.commit()
    with pytest.raises(Exception) as refused:
        save_target()
    assert refused.value.status_code == 409
    assert asyncio.run(runs.active()) == {"runId": run_id}
    stop_run(conn, run_id, reason="analystStopped")
    save_target()
    assert asyncio.run(runs.active()) == {"runId": None}


def test_runs_cut_off_by_a_restart_are_closed_and_paused_ones_kept(api):
    conn, runs, _, create_run, _ = api
    create_run(conn, scopeId="S-0001", request="t", mode="LIVE")
    create_run(conn, scopeId="S-0001", request="t", mode="LIVE")
    conn.execute("UPDATE runs SET status = 'held' WHERE runId = 'R-0002'")
    conn.commit()
    runs.close_interrupted_runs(conn)
    rows = conn.execute("SELECT status FROM runs ORDER BY runId").fetchall()
    assert [r["status"] for r in rows] == ["stopped", "held"]
