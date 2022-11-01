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





