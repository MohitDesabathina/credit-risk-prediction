import os,random,sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import pytest
from fastapi.testclient import TestClient
from simulation import Config,forecast
from registry import Registry
from server import app

def case(i=1,**kw):
    return Config(key=f"{i:032x}",**kw)

def test_metrics():
    from simulation import train
    report=train()[4]
    assert report["split"]==[600,200,200]
    assert sum(g["n"] for g in report["groups"])==200
    for name in ["baseline","raw","calibrated"]:
        assert 0<=report[name]["auc"]<=1
        assert 0<=report[name]["brier"]<=1

def test_reasons():
    for value in [100,3000,50000]:
        row=forecast(case(amount=value))
        assert 0<row["probability"]<1
        assert row["base"]+sum(r["weight"] for r in row["reasons"])==pytest.approx(row["margin"],abs=1e-5)
        assert all(r["feature"]!="Age" for r in row["reasons"])

def test_shift():
    from simulation import monitor
    assert monitor([])["psi"]=={}
    assert monitor([case(amount=50000).model_dump()]*30)["psi"]["Amount"]>0.2

def test_conflict(tmp_path):
    store=Registry(tmp_path/"runs.db")
    with ThreadPoolExecutor(6) as workers:
        results=list(workers.map(store.run,[case()]*12))
    assert all(row==results[0] for row in results)
    assert len(store.recent())==1
    with pytest.raises(ValueError):
        store.run(case(amount=2100))

def test_lock_and_damage(tmp_path):
    store=Registry(tmp_path/"runs.db")
    store.run(case())
    with closing(store.connect()) as db:
        db.execute("begin immediate")
        with pytest.raises(sqlite3.OperationalError):
            store.run(case(2))
        db.rollback()
        db.execute("update runs set payload='x'")
        db.commit()
    with pytest.raises(sqlite3.DatabaseError):
        store.get(case().key)
    assert store.get(case(2).key) is None

def test_api(tmp_path,monkeypatch):
    import server
    (tmp_path/".runtime").mkdir()
    monkeypatch.setattr(server,"ROOT",tmp_path)
    with TestClient(app) as client:
        body=case().model_dump()
        assert client.post("/runs",json=body).status_code==403
        assert client.post("/runs",json={**body,"amount":-1},headers={"X-Lab":"local"}).status_code==422
        assert client.post("/runs",json=body,headers={"X-Lab":"local"}).status_code==200

@pytest.mark.skipif(os.getenv("RISKLAB_SUITE")=="fast",reason="populated scenario archive")
def test_populated(tmp_path):
    store=Registry(tmp_path/"scenario.db")
    for i in range(500):store.run(case(i,amount=100+i))
    assert len(store.recent())==40
    assert store.get(case(0).key)["inputs"]["amount"]==100

