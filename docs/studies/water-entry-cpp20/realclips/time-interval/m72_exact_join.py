"""Exact exploratory side-view join; never interpolate solver states."""
import argparse
import json
from fractions import Fraction
from pathlib import Path
from m72_film_plan import film_plan


def exact(value):
    if type(value) not in (str, int):
        raise ValueError("use exact integer, decimal or rational seconds")
    return Fraction(value)


def join(case, duration_ms, mapping, manifest):
    if case not in ("B-I", "B-II"):
        raise ValueError("unknown experiment")
    if any(x.get("case") != case or x.get("view") != "side"
           for x in (mapping, manifest)):
        raise ValueError("both inputs must match the case and side view")
    if mapping.get("reference") != "simulation_time_at_frame_1020_s":
        raise ValueError("expected one predeclared frame-1020 anchor")
    anchor_id = mapping.get("mapping_id")
    if not isinstance(anchor_id, str) or not anchor_id.strip():
        raise ValueError("mapping provenance ID required")
    t0 = exact(mapping["t0_s"])
    plan = film_plan(case)
    if type(duration_ms) is not int or duration_ms not in plan["scenarios_ms"]:
        raise ValueError("scenario duration not declared for this experiment")
    if manifest.get("time_unit") != "s" or manifest.get("state_kind") != "solver_output":
        raise ValueError("use native solver outputs in seconds")
    states, seen_ids = {}, set()
    for row in manifest["states"]:
        t = exact(row["t_s"])
        state_id = row["state_id"]
        if not isinstance(state_id, str) or not state_id.strip():
            raise ValueError("nonempty state ID required")
        if t in states or state_id in seen_ids:
            raise ValueError("ambiguous time or repeated solver-state ID")
        states[t] = state_id
        seen_ids.add(state_id)
    rows = []
    end_step = plan["frames"][-1]["step"]
    for frame in plan["frames"]:
        target = t0 + Fraction(frame["step"] * duration_ms, 1000 * end_step)
        state_id = states.get(target)
        rows.append({"frame": frame["frame"], "step": frame["step"],
                     "requested_simulation_time_s": str(target),
                     "state_id": state_id,
                     "status": "EXACT_SOLVER_OUTPUT" if state_id is not None
                               else "MISSING_SIMULATION_STATE"})
    matched = sum(row["state_id"] is not None for row in rows)
    return {"case": case, "view": "side", "scenario_duration_ms": duration_ms,
            "anchor_id": anchor_id, "frame_1020_simulation_time_s": str(t0),
            "label": plan["label"], "matched_export_frames": matched,
            "missing_export_frames": len(rows) - matched,
            "verified_synchronization": False, "final_film_validation": False,
            "frames": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("B-I", "B-II"))
    parser.add_argument("duration_ms", type=int)
    parser.add_argument("mapping_json", type=Path)
    parser.add_argument("manifest_json", type=Path)
    args = parser.parse_args()
    try:
        result = join(args.case, args.duration_ms,
                      json.loads(args.mapping_json.read_text(encoding="utf-8")),
                      json.loads(args.manifest_json.read_text(encoding="utf-8")))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, ZeroDivisionError) as exc:
        parser.exit(2, f"synchronization input rejected: {exc}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
