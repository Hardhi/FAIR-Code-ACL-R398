"""Portable imports for the original R410 policies. No access to private cohort or labels."""
from types import SimpleNamespace
import ast,json,re
from collections import Counter
import guard99, contract99, clauses, language
import pipeline as pipe
import public145 as pub, observe150 as obs
from faircode.r98 import dump, dig, ids
j=SimpleNamespace(clauses=clauses, language=language)

def check_row(r):
    assert __debug__ and type(r["index"]) is int and r["index"]==r["tag"]["index"]
    assert r["split"] in ("evaluation","development")
    assert r["arm"] in ("public","typed","static")
    assert r["items"] and all(type(i) is int and 0<=i<10 for i in r["items"])
    assert set(r["items"].values())<={"Correctness Verification","Maintainability"}
    assert sorted(r["cv"])==sorted(i for i,d in r["items"].items() if d=="Correctness Verification")
    assert (r["arm"]=="public")==bool(r["probes"])
    if r["arm"]=="typed":
        assert r["split"]=="development" and r["active"] and contract99.eligible(r)
    assert all(set(v)=={"x","y","origin","mode","position"} for v in r["probes"])
    assert len({dig(v["x"]) for v in r["probes"]})==len(r["probes"])
    pipe.routes(r,r["z"])
