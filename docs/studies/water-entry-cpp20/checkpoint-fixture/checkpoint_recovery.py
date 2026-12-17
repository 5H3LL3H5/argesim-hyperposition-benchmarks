#!/usr/bin/env python3
"""Synthetic M62/M63 checkpoint protocol. No solver or external event effects."""
import argparse
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SCHEMA = "water-entry.synthetic-checkpoint/v1"
BINDING = {"run_id": "synthetic-m62-m63", "case_id": "fixture",
           "numerics": "int-ticks-v1"}
GEN = re.compile(r"g([0-9]{8})")
EVENT_AT = 3
END = 6
MAX_PAYLOAD = 16384

def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii") + b"\n"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def checksum_file(data):
    return (digest(data) + "\n").encode("ascii")

def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def write_sync(path, data):
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())

def read_small(path, maximum):
    with path.open("rb") as f:
        data = f.read(maximum + 1)
    if len(data) > maximum:
        raise ValueError("fixture payload too large")
    return data

def initial():
    return {"step": 0, "time_ticks": 0, "dt_ticks": 2, "event_ids": [],
            "phase_units": [40, 60], "transport_units": 0,
            "energy": {"initial": 25, "work": 0, "dissipation": 0, "kinetic": 25}}

def advance(prev):
    state = json.loads(encode(prev))
    state["step"] += 1
    state["time_ticks"] += state["dt_ticks"]
    state["phase_units"][0] -= 2
    state["phase_units"][1] += 2
    state["transport_units"] += 2
    if state["step"] == EVENT_AT:
        state["event_ids"].append("synthetic:contact:3")
        state["energy"]["work"] += 11
    state["energy"]["dissipation"] += 1
    e = state["energy"]
    e["kinetic"] = e["initial"] + e["work"] - e["dissipation"]
    return state

class WrongBinding(Exception):
    pass

def generations(root):
    return sorted(((int(m[1]), p) for p in root.iterdir()
                   if (m := GEN.fullmatch(p.name))), reverse=True)

def validate_generation(g, folder):
    raw = read_small(folder / "state.json", MAX_PAYLOAD)
    claimed = read_small(folder / "sha256", 65)
    if not hmac.compare_digest(claimed, checksum_file(raw)):
        raise ValueError("SHA-256 mismatch")
    record = json.loads(raw)
    if record.get("schema") != SCHEMA or record.get("binding") != BINDING:
        raise WrongBinding("verified generation has incompatible schema or run/build binding")
    if set(record) != {"schema", "binding", "generation", "state"} or record["generation"] != g:
        raise ValueError("generation metadata mismatch")
    state = record["state"]
    step = state["step"]
    if type(step) is not int or not 1 <= step <= END:
        raise ValueError("outside fixture range")
    expected = initial()
    for _ in range(step):
        expected = advance(expected)
    if encode(state) != encode(expected) or raw != encode(record):
        raise ValueError("noncanonical or inconsistent fixture state")
    return state

def recover(root):
    published = generations(root)
    rejected = []
    for g, folder in published:
        try:
            return validate_generation(g, folder), g, rejected
        except (ValueError, KeyError, TypeError, AttributeError, OSError):
            rejected.append(g)
    if published:
        raise RuntimeError("no verified generation; refuse fresh start")
    return initial(), 0, []

def save(root, g, state, interrupt):
    stage = Path(tempfile.mkdtemp(prefix=".staging-", dir=root))
    data = encode({"schema": SCHEMA, "binding": BINDING,
                   "generation": g, "state": state})
    write_sync(stage / "state.json", data)
    write_sync(stage / "sha256", checksum_file(data))
    sync_dir(stage)
    in_event = state["step"] == EVENT_AT
    if in_event and interrupt == "before-publish":
        os._exit(91)
    target = root / f"g{g:08d}"
    if target.exists():
        raise FileExistsError(target)
    os.rename(stage, target)
    if in_event and interrupt == "after-rename":
        os._exit(91)
    sync_dir(root)
    if in_event and interrupt == "after-commit":
        os._exit(91)

def run(root, until, interrupt):
    # Pre-existing private directory on one filesystem; this is not a distributed lock.
    with (root / ".lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state, recovered_gen, rejected = recover(root)
        starting_step = state["step"]
        if until < starting_step:
            raise ValueError("target precedes the verified checkpoint")
        # A corrupt generation remains preserved for diagnosis and never gets reused.
        published = generations(root)
        next_gen = 1 + (published[0][0] if published else 0)
        while state["step"] < until:
            state = advance(state)
            save(root, next_gen, state, interrupt)
            next_gen += 1
        print(encode({"recovered_gen": recovered_gen, "starting_step": starting_step,
                      "rejected": rejected, "state": state,
                      "state_sha256": digest(encode(state))}).decode(), end="")

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="m62m63-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ref = self.result(self.new("reference"), END)
        self.assertEqual(self.ref["state"]["event_ids"], ["synthetic:contact:3"])

    def new(self, name):
        path = self.root / name
        path.mkdir(mode=0o700)
        return path

    def child(self, path, until=END, interrupt=None):
        argv = [sys.executable, __file__, "run", str(path), "--until", str(until)]
        if interrupt:
            argv += ["--interrupt", interrupt]
        return subprocess.run(argv, capture_output=True, check=False)

    def result(self, path, until=END):
        cp = self.child(path, until)
        self.assertEqual(cp.returncode, 0, cp.stderr.decode())
        return json.loads(cp.stdout)

    def assert_replay(self, result, step):
        self.assertEqual(result["starting_step"], step)
        self.assertEqual(result["state_sha256"], self.ref["state_sha256"])
        self.assertEqual(result["state"], self.ref["state"])

    def test_exit_before_publish(self):
        path = self.new("before")
        self.assertEqual(self.child(path, interrupt="before-publish").returncode, 91)
        self.assertEqual(len(list(path.glob(".staging-*"))), 1)
        self.assertFalse((path / "g00000003").exists())
        self.assert_replay(self.result(path), 2)

    def test_exit_after_rename_without_power_loss(self):
        path = self.new("after-rename")
        self.assertEqual(self.child(path, interrupt="after-rename").returncode, 91)
        self.assert_replay(self.result(path), 3)

    def test_exit_after_durable_commit(self):
        path = self.new("after-commit")
        self.assertEqual(self.child(path, interrupt="after-commit").returncode, 91)
        self.assert_replay(self.result(path), 3)

    def test_corrupt_event_commit_falls_back_to_before_event(self):
        path = self.new("corrupt")
        self.result(path, 3)
        bad = path / "g00000003" / "state.json"
        bad.write_bytes(b"corrupt")
        resumed = self.result(path)
        self.assert_replay(resumed, 2)
        self.assertEqual(resumed["rejected"], [3])
        self.assertEqual(bad.read_bytes(), b"corrupt")
        self.assertEqual(self.result(path)["starting_step"], END)

    def test_missing_hash_falls_back_after_event(self):
        path = self.new("missing-hash")
        self.result(path, 4)
        (path / "g00000004" / "sha256").unlink()
        resumed = self.result(path)
        self.assert_replay(resumed, 3)
        self.assertEqual(resumed["rejected"], [4])

    def test_checksum_consistent_wrong_binding_stops(self):
        path = self.new("wrong-binding")
        self.result(path, 3)
        folder = path / "g00000003"
        record = json.loads((folder / "state.json").read_bytes())
        record["binding"]["case_id"] = "not-ours"
        raw = encode(record)
        (folder / "state.json").write_bytes(raw)
        (folder / "sha256").write_bytes(checksum_file(raw))
        cp = self.child(path)
        self.assertNotEqual(cp.returncode, 0)
        self.assertIn(b"incompatible schema or run/build binding", cp.stderr)

    def test_checksum_consistent_duplicate_event_falls_back(self):
        path = self.new("duplicate-event")
        self.result(path, 3)
        folder = path / "g00000003"
        record = json.loads((folder / "state.json").read_bytes())
        record["state"]["event_ids"] *= 2
        raw = encode(record)
        (folder / "state.json").write_bytes(raw)
        (folder / "sha256").write_bytes(checksum_file(raw))
        resumed = self.result(path)
        self.assert_replay(resumed, 2)
        self.assertEqual(resumed["rejected"], [3])

    def test_no_valid_generation_refuses_fresh_start(self):
        path = self.new("all-corrupt")
        self.result(path, 1)
        (path / "g00000001" / "sha256").write_bytes(b"wrong")
        cp = self.child(path)
        self.assertNotEqual(cp.returncode, 0)
        self.assertIn(b"no verified generation", cp.stderr)
        self.assertEqual(len(generations(path)), 1)

    def test_second_writer_cannot_start(self):
        path = self.new("double-writer")
        with (path / ".lock").open("a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            cp = self.child(path)
            self.assertNotEqual(cp.returncode, 0)
            self.assertIn(b"BlockingIOError", cp.stderr)
        self.assertEqual(generations(path), [])

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        unittest.main(argv=[sys.argv[0], "-v"])
    else:
        ap = argparse.ArgumentParser(description=__doc__)
        ap.add_argument("command", choices=["run"])
        ap.add_argument("directory", type=Path)
        ap.add_argument("--until", type=int, required=True, choices=range(1, END + 1))
        ap.add_argument("--interrupt", choices=["before-publish", "after-rename", "after-commit"])
        args = ap.parse_args()
        run(args.directory, args.until, args.interrupt)
