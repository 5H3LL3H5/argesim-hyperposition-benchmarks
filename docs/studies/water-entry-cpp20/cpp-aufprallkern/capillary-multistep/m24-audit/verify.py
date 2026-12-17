"""Recompute the acceptance envelope from the independent trial logs (stdlib only)."""
import csv
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "results"
TAU = math.sqrt(998.2 * .20 * .20 * .20 / .0728)
LIMIT = 32 * 2.0**-52
SPEED = .05 * .2 / TAU
BOUNDS = {"err_jump_rel": .05, "drift_moment_rel": .001, "max_u_m_s": SPEED,
          "water_err_rel": 1e-12, "air_err_rel": 1e-12,
          "gcl_used": LIMIT, "max_out": 1., "omitted_jump": 1e-14,
          "minor_max": LIMIT}

def check(ok, message):
    if not ok:
        raise ValueError(message)

def read(path):
    with path.open(newline="") as stream:
        return [dict((k, float(v)) for k, v in row.items()) for row in csv.DictReader(stream)]

def verify(rows, count, allow_partial=False):
    check(0 < len(rows) <= count, "step count")
    if not allow_partial:
        check(len(rows) == count, "incomplete horizon")
    for step, row in enumerate(rows, start=1):
        check(all(math.isfinite(x) for x in row.values()), "non-finite sample")
        check(row["step"] == step, "out-of-order sample")
        for key, i in [("t_pre_s", step-1), ("t_post_s", step)]:
            check(abs(row[key]-TAU*i/count) <= 8e-15, "time axis")
        check(row["height_sources"] > 0, "empty height map")
        check(row["water_kg"] > 0 and row["air_kg"] > 0, "phase absent")
        check(abs(abs(row["jump_Pa"]/.728-1.) - row["err_jump_rel"]) < 1e-14, "jump mismatch")
        check((row["gcl_raw"] > LIMIT) == (row["pcg_extra"] > 0), "reprojection rule")
        for key, upper in BOUNDS.items():
            check(0 <= row[key] <= upper, key + " out of range")
    return {key: max(row[key] for row in rows) for key in BOUNDS}

def snapshot(name, idx, n=24):
    rows = read(DATA/(name+".csv"))
    check(len(rows) == n**3, "truncated snapshot")
    failures = []
    terms = []
    for i, row in enumerate(rows):
        xyz = [i%n, i//n%n, i//(n*n)]
        check(row["id"] == i and [row[t] for t in "xyz"] == xyz, "cell coordinates")
        check(0 <= row["alpha"] <= 1, "invalid fraction")
        outgoing, incoming = 0., 0.
        for d, key in enumerate(("positive_x","positive_y","positive_z")):
            j = i + (n-1 if xyz[d] == 0 else -1) * (n**d)
            for value in (-rows[j][key], row[key]):
                check(math.isfinite(value), "invalid face")
                if value >= 0:
                    outgoing += value
                else:
                    incoming -= value
        check(outgoing <= 1, "donor overrun")
        if i == idx:
            terms = [outgoing, incoming, abs(outgoing-incoming)]
        if abs(outgoing-incoming) > LIMIT:
            failures.append(i)
    print(name, "cell",idx,"out/in/residual", *terms, "GCL failures", failures)
    if name == "gcl128":
        check(len(failures)==2 and failures[0]==idx, "historical GCL failure")
    else:
        check(not failures, "unexpected failed GCL")
    if name == "height256":
        jump = abs(rows[idx]["alpha"]-rows[idx+n]["alpha"])
        check(jump > 1e-14 and abs(jump-5.884748005780231e-13)<1e-23, "missing face jump")
    return rows

class Regression(unittest.TestCase):
    def test_bad_trace(self):
        rows = read(DATA / "trial-24-256.csv")
        verify(rows,256)
        with self.assertRaises(ValueError):
            verify(rows[:-1],256)
        for key, value in [("step", 8), ("water_err_rel", 1.01e-12), ("air_err_rel", 1.01e-12),
                           ("max_u_m_s", float("nan")), ("max_u_m_s", SPEED*1.001),
                           ("gcl_used", math.nextafter(LIMIT, 1.)),("height_sources", 0),
                           ("jump_Pa", .728), ("omitted_jump", 2.e-14), ("drift_moment_rel",.0011)]:
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    verify([dict(rows[0], **{key:value})]+rows[1:],256)

def main():
    snapshot("gcl128",575)
    snapshot("height256",9375)
    donor = snapshot("trial-24-128-donor",9975)
    check(donor[9975]["alpha"] > LIMIT, "missing minority phase")
    for mode,n,count in (("trial",24,128),("trial",24,256),("trial",24,512),("trial",32,256),("corner",24,128)):
        tag=f"{mode}-{n}-{count}"
        rows=read(DATA/(tag+".csv"))
        text=(DATA/(tag+".txt")).read_text()
        partial=len(rows)<count
        limits=verify(rows,count,allow_partial=partial)
        if mode=="corner":
            check(rows[:121]==read(DATA / "trial-24-128.csv"),"changed common prefix")
            check("oriented_step=122 donors=1" in text and "oriented_step=126 donors=1" in text,
                  "missing directional checks")
        if partial:
            check(tag=="trial-24-128" and len(rows)==121,"unexpected partial")
            check("HOLD" in text and "stop=" in text, "missing partial-run cause")
        else:
            check(tag!="trial-24-128","lost known failure")
            check("terminal_height_sources=" in text and "internal trial gates satisfied" in text, "terminal field")
        print(tag, "HOLD" if partial else "FULL", len(rows), "end_s", rows[-1]["t_post_s"],
              "jump_range", min(r["jump_Pa"] for r in rows), max(r["jump_Pa"] for r in rows),
              "max_normalized_speed", limits["max_u_m_s"]*TAU/.2)
        print("maxima",limits)
    print("Record integrity only. No project status changed.")

if __name__=="__main__":
    if len(sys.argv)>1:
        unittest.main()
    else:
        main()
