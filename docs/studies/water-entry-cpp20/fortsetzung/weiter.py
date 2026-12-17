#!/usr/bin/env python3
"""Read-only planner for the persistent water-entry milestone ledger."""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
DEFAULT = Path(__file__).with_name("FORTSCHRITT.json")

def read(path):
    raw=Path(path).read_bytes()
    doc=json.loads(raw)
    if doc.get("schema")!="water-entry-roadmap/1" or doc.get("work_state") not in {"continue","completed","cancelled"}:
        raise ValueError("unknown continuation schema or invalid state")
    ts=doc.get("tasks",[])
    if [t.get("id") for t in ts]!=list(range(1,101)):
        raise ValueError("exactly 100 unique ordered milestone IDs required")
    by={t["id"]:t for t in ts}
    for t in ts:
        i=t["id"]; s=t["state"]; d=t["requires"]
        if s not in {"todo","pass","hold"} or not isinstance(d,list) or len(set(d))!=len(d) or any(not 1<=j<i for j in d):
            raise ValueError(f"{i}: invalid status or prerequisite graph")
        if not t.get("criterion"):
            raise ValueError(f"{i}: missing pass criterion")
        if s in {"pass","hold"}:
            if not re.fullmatch(r"[a-f0-9]{40}",t.get("evidence_commit","")) or not t.get("evidence_path"):
                raise ValueError(f"{i}: immutable evidence required")
        if s=="hold" and not t.get("blocker"):
            raise ValueError(f"{i}: HOLD without exact blocker")
        if s=="pass" and any(by[j]["state"]!="pass" for j in d):
            raise ValueError(f"{i}: PASS despite open prerequisites")
    if (doc["work_state"]=="completed" or by[100]["state"]=="pass") and not all(t["state"]=="pass" for t in ts):
        raise ValueError("cannot close before all verified passes")
    return doc,by,hashlib.sha256(raw).hexdigest()

def select(doc,by):
    if doc["work_state"]!="continue":
        return []
    return [t["id"] for t in doc["tasks"]
            if t["state"]=="todo" and all(by[j]["state"]=="pass" for j in t["requires"])
            and (t["id"]!=100 or all(by[j]["state"]=="pass" for j in range(1,100)))]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("ledger",nargs="?",type=Path,default=DEFAULT)
    args=p.parse_args()
    doc,by,digest=read(args.ledger)
    ready=select(doc,by)
    print(json.dumps({"sha256":digest,"counts":Counter(t["state"] for t in by.values()),"work_state":doc["work_state"],"next_ready":ready[0] if ready else None,"ready":ready,"hold":[{"id":t["id"],"blocker":t["blocker"]} for t in by.values() if t["state"]=="hold"]},ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
