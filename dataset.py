import hashlib
from pathlib import Path
import urllib.request

URL="https://archive.ics.uci.edu/static/public/144/statlog+german+credit+data.zip"
EXPECTED="e12d9d5def6845c0622634a1cd2ab87fa470668c4298f1ec52a4e403376a435b"

def check(online=False):
    path=Path(__file__).resolve().parent/".runtime/credit.zip"
    if not path.exists() and online:
        with urllib.request.urlopen(URL,timeout=45) as response:
            raw=response.read()
        if hashlib.sha256(raw).hexdigest()!=EXPECTED:
            raise ValueError("Unexpected UCI download")
        with path.open("xb") as file:
            file.write(raw)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=EXPECTED:
        raise ValueError("UCI checksum mismatch")
    return path

