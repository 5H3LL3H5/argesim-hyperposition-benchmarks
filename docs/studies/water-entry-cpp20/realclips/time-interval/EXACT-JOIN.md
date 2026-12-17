# Exploratory side-view preflight

Given a **predeclared** simulation time at export frame 1020, match the
elapsed scenario times to the exact time of native solver outputs. Use
JSON integer seconds or decimal/rational strings. Example:

    python3 -B m72_exact_join.py B-I 150 anchor.json states.json

Anchor: case, view=side, mapping_id, reference=simulation_time_at_frame_1020_s,
t0_s. Manifest: case, view=side, time_unit=s, state_kind=solver_output,
states (t_s and state_id per row). If the genuine solver outputs are not
present, the output panel must say "Simulationszustand fehlt". Ignore nominal
playback FPS for this join. Do not select an anchor or scenario by maximizing
agreement with the result, and do not infer synchronization of the top view.
The caller must validate provenance and existence of native artifacts before
rendering; declaring them here is not evidence that they exist. This preflight
is not a renderer and does not clear M72 or accept a film.

    python3 -B -m unittest -v test_m72_exact_join
