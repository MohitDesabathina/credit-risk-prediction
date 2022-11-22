from pathlib import Path
from registry import Registry
from simulation import Config
import time,uuid,json
from simulation import train
Path('evidence/metrics.json').write_text(json.dumps(train()[4],indent=2))

db=Registry(Path(".runtime")/(uuid.uuid4().hex+".db"))
rows=["elapsed_ns"]
for i in range(1500):
    c=Config(key=f"{i:032x}",amount=100+i*5)
    t=time.perf_counter_ns()
    result=db.run(c)
    elapsed=time.perf_counter_ns()-t
    if i>=1000:rows.append(str(elapsed))
    assert 0<result["probability"]<1
Path("evidence/hot.csv").write_text("\n".join(rows)+"\n")

