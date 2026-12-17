"""Render-input plan for an interval-based, exploratory side comparison."""
from fractions import Fraction
import json
from m73_interval import cadence, envelope, DURATION_MS

PROFILE_MS = {"B-I": (150,), "B-II": (150,160,167)}
NOMINAL_MS = {"B-I":150,"B-II":160}


def film_plan(case):
    full = envelope(case,1020,1176)
    K0 = cadence(1020)
    low, high = DURATION_MS[case]
    profiles = sorted(set((low, high, *PROFILE_MS[case])))
    rows = []
    for n in range(1020,1177):
        row = envelope(case,n,n,reference="impact")
        step = cadence(n)-K0
        elapsed = envelope(case,1020,n)
        rows.append({"frame":n,"step":step,"elapsed_min_ms":elapsed["min_ms"],
                     "elapsed_max_ms":elapsed["max_ms"],"impact_min_ms":row["min_ms"],
                     "impact_max_ms":row["max_ms"],
                     "scenarios_ms":{str(t):float(Fraction(step*t,120)) for t in profiles}})
    return {"case":case,"view":"side","nominal_duration_ms":NOMINAL_MS[case],
            "scenarios_ms":profiles,"duration_band_ms":[full["min_ms"],full["max_ms"]],
            "label":"Zeitband aus Messszenarien; Kameratakt nicht verifiziert",
            "comparison_mode":"EXPLORATORY_SIDE_FILM", "allowed_to_render_when_simulation_available":True,
            "verified_synchronization":False, "final_film_validation":False,
            "reference_for_scenarios":"elapsed_from_frame_1020","frames":rows}


if __name__=="__main__":
    print(json.dumps({c:film_plan(c) for c in ("B-I","B-II")},ensure_ascii=False,indent=2))
