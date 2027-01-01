from functools import lru_cache
from zipfile import ZipFile

import numpy as np
from pydantic import BaseModel, ConfigDict, Field
from sklearn.linear_model import LogisticRegression
from metrics import drift, holdout, operating_point
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import xgboost as xgb
from dataset import check

FEATURES=["Months","Amount","Installment band","Existing credits"]

class Config(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    key:str=Field(pattern=r"^[0-9a-f]{32}$")
    name:str=Field(default="Trial",pattern=r"^[A-Za-z0-9 -]{1,32}$")
    months:int=Field(default=18,ge=1,le=120)
    amount:int=Field(default=3000,ge=100,le=50000)
    band:int=Field(default=2,ge=1,le=4)
    credits:int=Field(default=1,ge=1,le=4)


@lru_cache(maxsize=1)
def train():
    return fit_split(23)


def partition(y, seed):
    pool,test=train_test_split(np.arange(len(y)),test_size=200,stratify=y,random_state=seed)
    fit,cal=train_test_split(pool,test_size=200,stratify=y[pool],random_state=seed)
    return fit,cal,test


def fit_split(seed):
    """Fit fresh estimators without updating the cached interactive model."""
    path=check()
    with ZipFile(path) as archive:
        rows=[line.split() for line in archive.read("german.data").decode("ascii").splitlines()]
    x=np.array([[int(r[j]) for j in (1,4,7,15)] for r in rows],dtype=float)
    age=np.array([int(r[12]) for r in rows])
    y=np.array([int(r[20])-1 for r in rows])
    if len(rows)!=1000 or y.sum()!=300:
        raise ValueError("Unexpected dataset")
    fit,cal,test=partition(y,seed)
    baseline=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500)).fit(x[fit],y[fit])
    model=xgb.XGBClassifier(n_estimators=60,max_depth=3,learning_rate=.06,n_jobs=1,random_state=23).fit(x[fit],y[fit])
    def margin(idx):
        return model.predict(x[idx],output_margin=True).reshape(-1,1)
    sigmoid=LogisticRegression().fit(margin(cal),y[cal])
    p=sigmoid.predict_proba(margin(test))[:,1]
    groups=[]
    for label,mask in (("Under 30",age[test]<30),("30 and older",age[test]>=30)):
        target=y[test][mask]
        pred=p[mask]
        groups.append(dict(group=label,n=int(mask.sum()),observed=float(target.mean()),predicted=float(pred.mean()),
            **operating_point(target, pred, 0.30)))
    report=holdout(y[test], baseline.predict_proba(x[test])[:,1], model.predict_proba(x[test])[:,1], p)
    report.update(groups=groups,split=[len(fit),len(cal),len(test)],slope=float(sigmoid.coef_[0,0]),
        intercept=float(sigmoid.intercept_[0]),model=f"german-{seed}-v1")
    return model,sigmoid,baseline,x[fit],report


def forecast(c):
    model,sigmoid,baseline,ref,report=train()
    v=np.array([[c.months,c.amount,c.band,c.credits]],dtype=float)
    tree=model.get_booster()
    parts=tree.inplace_predict(v,predict_type="margin")
    attr=tree.predict(xgb.DMatrix(v,nthread=1),pred_contribs=True)[0]
    if not np.isclose(attr.sum(),parts[0],atol=1e-5):
        raise ArithmeticError("Explanation did not reconcile")
    support = [dict(feature=name, value=int(value), min=int(lo), max=int(hi),
                    outside=bool(value < lo or value > hi))
               for name, value, lo, hi in zip(FEATURES, v[0], ref.min(axis=0), ref.max(axis=0))]
    return dict(support=support, probability=float(sigmoid.predict_proba(parts.reshape(1,1))[0,1]),
        baseline=float(baseline.predict_proba(v)[0,1]),margin=float(parts[0]),base=float(attr[-1]),
        reasons=sorted([dict(feature=k,weight=float(w)) for k,w in zip(FEATURES,attr[:-1])],
                       key=lambda r:abs(r["weight"]),reverse=True),model=report["model"])


def monitor(inputs):
    if len(inputs)<20:return {"samples":len(inputs),"psi":{}}
    ref=train()[3]
    x=np.array([[r[k] for k in ("months","amount","band","credits")] for r in inputs])
    return {"samples":len(x),"psi":{name:drift(ref[:,i],x[:,i]) for i,name in enumerate(FEATURES)}}



