"""Recompute only the released tables, using no model, network, or candidate execution."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "Data"
sys.path.insert(0, str(HERE / "paper"))

def verify():
    if not __debug__:
        raise RuntimeError("Integrity checks require Python without -O")
    seen = set()
    for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        expected, name = line.split("  ", 1)
        file = (ROOT / name).resolve()
        assert ROOT in file.parents and file.is_file() and name not in seen, name
        assert hashlib.sha256(file.read_bytes()).hexdigest() == expected, name
        seen.add(name)
    present = {p.relative_to(ROOT).as_posix() for d in (DATA, HERE)
               for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    assert seen == present, sorted(seen ^ present)
    print(f"SHA-256 verified: {len(seen)} files",flush=True)

def difficulty():
    counts = json.loads((DATA/"difficulty/error_counts.json").read_bytes())
    order = ("Easy","Medium","Hard")
    assert set(counts)=={"direct","debate","codejudge","checkeval","legacy_paper_only"}
    print("\nTable 10 / Figure 7 (archived protocol only, not R410)")
    print("MAE: Easy (2107), Medium (1472), Hard (2364)")
    for method, groups in counts.items():
        assert set(groups)==set(order)
        metrics = []
        for level, size in zip(order, (2107,1472,2364),strict=True):
            h = groups[level]
            assert len(h)==10 and sum(h)==size and all(type(v)==int and v>=0 for v in h)
            metrics.append(sum(i*n for i,n in enumerate(h))/size)
        print(method, *(format(v, ".3f") for v in metrics))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--replay", action="store_true", help="check controlled decisions from all call records")
    p.add_argument("--stats", action="store_true", help="six paired tests; requires NumPy")
    p.add_argument("--smoke", action="store_true", help="also exercise R410 using a synthetic scripted example")
    args=p.parse_args()
    verify()
    from replay import replay
    import tables
    print("Tables 1 and 2 describe the studies and methods. No results for Tables 5, 6 or 7 in this release.")
    if args.replay:
        replay(DATA)
    tables.controlled(DATA,args.stats)
    tables.pilot(DATA)
    difficulty()
    tables.routing(DATA)
    print("Table 11: the published CodeBERT Hit@1 uses two rounding steps; see README.")
    if args.smoke:
        sys.stdout.flush()
        subprocess.run([sys.executable,"-B",str(HERE/"R410"/"smoke410.py")],check=True)
    print("Released checks passed.")

if __name__ == "__main__":
    main()
