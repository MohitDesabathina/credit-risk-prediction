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





