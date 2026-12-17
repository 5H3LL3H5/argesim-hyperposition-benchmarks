"""Preflight the acceptance contract; no real release/media admission."""
import json
from pathlib import Path
C=json.loads(Path(__file__).with_name("validation-contract.v1.json").read_text())
def judge(delta,uncertainty,limit,visible,mapped,needs_clock):
    if not visible or (needs_clock and not mapped):
        return "UNRESOLVED"
    if not (delta>=0 and uncertainty>=0 and limit>0):
        raise ValueError("invalid error interval or limit")
    if delta+uncertainty<=limit:
        return "PASS"
    if max(0,delta-uncertainty)>limit:
        return "FAIL"
    return "UNRESOLVED"
assert len(C["metrics"]) == len({x["id"] for x in C["metrics"]}) == 7
assert all(x["limit"]>0 for x in C["metrics"])
assert judge(.04,.01,.06,True,True,True)=="PASS"
assert judge(.10,.01,.06,True,True,True)=="FAIL"
assert judge(.06,.02,.06,True,True,True)=="UNRESOLVED"
assert judge(0,0,.06,False,True,False)=="UNRESOLVED"
assert judge(0,0,.06,True,False,True)=="UNRESOLVED"
assert judge(.01,.01,.06,True,False,False)=="PASS"
try:
    judge(-1,0,.06,True,True,False)
except ValueError:
    pass
else:
    raise AssertionError("negative discrepancy accepted")
print("M57 PASS: seven preregistered metric families; uncertainty, visibility and absolute-clock negative controls")
