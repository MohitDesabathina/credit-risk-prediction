from contextlib import closing

import pytest
import sqlite3
from fastapi.testclient import TestClient

import registry
import server
from simulation import Config


def test_replay_avoids_inference(tmp_path, monkeypatch):
    store = registry.Registry(tmp_path / "runs.sqlite")
    scenario = Config(key="1" * 32)
    saved = store.run(scenario)
    monkeypatch.setattr(registry, "forecast", lambda _: pytest.fail("replay reran inference"))
    assert store.run(scenario) == saved
    with pytest.raises(registry.Conflict):
        store.run(Config(key=scenario.key, amount=1800))


@pytest.mark.parametrize("column", ["id", "name"])
def test_snapshot_rejects_metadata_changes(tmp_path, column):
    store = registry.Registry(tmp_path / "runs.sqlite")
    store.run(Config(key="1" * 32))
    with closing(store.connect()) as db, db:
        db.execute(f"update runs set {column}=?", ("2" * 32,))
    with pytest.raises(sqlite3.DatabaseError):
        store.recent()


def test_report_reads_one_snapshot(tmp_path, monkeypatch):
    (tmp_path / ".runtime").mkdir()
    monkeypatch.setattr(server, "ROOT", tmp_path)
    with TestClient(server.app) as client:
        store = server.app.state.registry
        for i in range(41):
            store.run(Config(key=f"{i:032x}", name=f"Trial {i}"))
        connect = store.connect
        sql = []

        def traced():
            db = connect()
            db.set_trace_callback(sql.append)
            return db

        monkeypatch.setattr(store, "connect", traced)
        response = client.get("/report")
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["x-frame-options"] == "DENY"
        assert len(sql) == 1 and sql[0].lower().startswith("select")
        report = response.json()
        assert len(report["recent"]) == report["drift"]["samples"] == 40
        assert report["recent"][0]["name"] == "Trial 40"
        assert report["recent"][-1]["name"] == "Trial 1"
        invalid = client.post("/runs", json={"key":"invalid-input"}, headers={"X-Lab":"local"})
        assert invalid.status_code == 422
        assert "invalid-input" not in invalid.text
        with closing(connect()) as db, db:
            db.execute("update runs set name='broken'")
        assert client.get("/report").status_code == 503

