"""Exploratory time interval for Cornell side views only; never certification."""
import argparse
import json
from fractions import Fraction


DURATION_MS = {"B-I": (133, 179), "B-II": (148, 192)}
CONTACT_K = (35, 41)


def cadence(frame):
    if type(frame) is not int or not 1020 <= frame <= 1176:
        raise ValueError("outside the supported 1020–1176 window")
    return (57 * (frame - 1009) + 73) // 74


def envelope(case, start, end, view="side", reference="from_frame"):
    if view != "side" or case not in DURATION_MS:
        raise ValueError("interval available for B-I/B-II side views only")
    k0, k1 = cadence(start), cadence(end)
    if start > end:
        raise ValueError("reversed frame interval")
    if reference == "from_frame":
        offsets = (k1 - k0,)
    elif reference == "impact":
        offsets = (k0 - CONTACT_K[1], k1 - CONTACT_K[0])
    else:
        raise ValueError("unsupported time reference")
    # Independent outer combinations form a conservative scenario envelope,
    # not a statistical interval or guaranteed physical uncertainty bound.
    t = [Fraction(d * off, 120) for d in DURATION_MS[case] for off in offsets]
    return {"case": case, "view": view, "frames": [start, end], "reference": reference,
            "k_frames": [k0, k1], "min_ms": float(min(t)), "max_ms": float(max(t)),
            "status": "EXPLORATORY_SCENARIO_INTERVAL", "absolute_camera_time_verified": False,
            "eligible_for_final_film_validation": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("case", choices=DURATION_MS)
    p.add_argument("start", type=int)
    p.add_argument("end", type=int)
    p.add_argument("--view", default="side")
    p.add_argument("--reference", choices=("from_frame", "impact"), default="from_frame")
    a = p.parse_args()
    print(json.dumps(envelope(a.case, a.start, a.end, a.view, a.reference), indent=2))
