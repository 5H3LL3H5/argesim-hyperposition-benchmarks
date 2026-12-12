"""Offline first-candidate adapter for the pinned v12 local Gate 5 lane.

All callers use the same pre-existing owner-controlled directory on one local
POSIX filesystem and preserve its reservation file and lock inode. The operator
supplies protected deployment configuration and current checkout and Draft pins.

The producer and readback are injected. Their contract is documented alongside
the first-candidate reservation fixture in the v12 harness.
"""

import json
import re
import secrets
import shutil
import time

from scripts import v12_candidate_readiness as readiness
from scripts.release_archive_guard import SHA, require, unique_object
from tools.review_workflows import common
from tools.review_workflows.v12_candidate_reservation import _persist
from tools.review_workflows.w10_final_release_acceptance import (
    ED25519_SIG_LEN,
    _normalize_ed25519_spki_pem,
    _verify_ed25519_signature,
)

MODE = "produce_candidate"
ROLE = "independent_source_reviewer"
PURPOSE = "gate5_local_candidate"
RUN_STATUSES = ("queued", "in_progress", "completed")


def _reject_json_constant(value):
    raise ValueError(f"invalid JSON constant {value}")


def _object(raw):
    data = json.loads(raw.decode("ascii"), object_pairs_hook=unique_object,
                      parse_constant=_reject_json_constant)
    require(isinstance(data, dict), "expected a JSON object")
    return data


def _check_freshness(issued_at, max_age):
    now = int(time.time())
    require(type(issued_at) is int and now - max_age <= issued_at <= now,
            "source review is stale or future-dated")


def _candidate_key(trust, checkout_head, checkout_tree, draft):
    require(trust["repository"] == readiness.REPO and type(trust["pr"]) is int
            and trust["pr"] == readiness.PR, "deployment configuration must bind Draft #152")
    head, tree, base = trust["head"], trust["tree"], trust["base"]
    require(all(SHA.fullmatch(pin) for pin in (head, tree, base)),
            "full head, tree and base pins required in deployment configuration")
    current_base = readiness.validate_draft(checkout_head, draft)
    require((head, tree, base) == (checkout_head, checkout_tree, current_base),
            "deployment pins disagree with current checkout or Draft #152")
    return dict(repository=readiness.REPO, pr=readiness.PR, head=head, tree=tree, base=base,
                edition=readiness.EDITION, mode=MODE)


def _verify_source_review(trust, key, receipt, signature):
    require(trust.get("role") == ROLE and trust.get("purpose") == PURPOSE
            and trust.get("reviewer") == "Astra" and trust.get("algorithm") == "ed25519",
            "public trust role, purpose, reviewer or algorithm mismatch")
    author = trust["source_author"]
    require(isinstance(author, str) and author.isascii() and author.isprintable()
            and author and author == author.strip() and author.casefold() != "astra",
            "independent source author required in public trust")
    max_age = trust["max_age_seconds"]
    require(type(max_age) is int and max_age > 0, "positive review age limit required in public trust")
    require(isinstance(receipt, bytes) and receipt and isinstance(signature, bytes)
            and len(signature) == ED25519_SIG_LEN, "exact review bytes and detached Ed25519 signature required")
    pem = _normalize_ed25519_spki_pem(trust["public_key_pem"])
    openssl = shutil.which("openssl")
    require(openssl, "OpenSSL required for Ed25519 verification")
    verified, _ = _verify_ed25519_signature(openssl, pem, receipt, signature)
    require(verified, "source review signature verification failed")

    review = _object(receipt)
    scope = dict(issue=132, scope="SOURCE_132", verdict="PASS", tree=key["tree"], mode=key["mode"],
                 role=ROLE, purpose=PURPOSE, author=author)
    require(type(review.get("issue")) is int and type(review.get("pr")) is int
            and all(review.get(field) == value for field, value in scope.items()),
            "source review scope, tree, mode or author mismatch")
    readiness.validate_source_review(review, key["head"], key["base"])
    issued_at = review.get("issued_at")
    _check_freshness(issued_at, max_age)
    return issued_at, max_age


def _run_identity(run_id, attempt):
    require(type(run_id) is int and run_id > 0 and type(attempt) is int and attempt > 0,
            "positive run ID and attempt required")
    return [run_id, attempt]


def _read_reservation(path, key):
    try:
        record = _object(path.read_bytes())
    except FileNotFoundError:
        return None
    require(record.get("key") == key and type(record["key"]["pr"]) is int,
            "reservation belongs to a different candidate key")
    require(re.fullmatch(r"[0-9a-f]{32}", record["reservation_id"]), "invalid local reservation ID")
    fields = {"key", "reservation_id", "state"}
    if "ack" in record:
        fields.add("ack")
        require(record["ack"] == _run_identity(*record["ack"]), "invalid stored acknowledgement")
    if record["state"] == "BOUND":
        fields.update(("run_id", "attempt", "status"))
        identity = _run_identity(record["run_id"], record["attempt"])
        require(record.get("ack", identity) == identity and record["status"] in RUN_STATUSES,
                "inconsistent bound reservation")
    else:
        require(record["state"] == "STARTING", "unknown reservation state")
    require(record.keys() == fields, "invalid local reservation fields")
    return record


def _bind(path, record, runs):
    require(len(runs) == 1, "unique local run readback required")
    run, = runs
    require(run["key"] == record["key"] and type(run["key"]["pr"]) is int
            and run["reservation_id"] == record["reservation_id"],
            "readback does not match the candidate key and reservation")
    run_id, attempt = run["run_id"], run["attempt"]
    identity = _run_identity(run_id, attempt)
    require(record.get("ack", identity) == identity, "acknowledgement disagrees with run readback")
    status, conclusion = run["status"], run["conclusion"]
    require((status in RUN_STATUSES[:2] and conclusion is None)
            or (status, conclusion) == ("completed", "success"),
            "local run failed or has an unknown status")
    if record["state"] == "BOUND":
        require((run_id, attempt) == (record["run_id"], record["attempt"]),
                "readback replaced the bound run or attempt")
        require(RUN_STATUSES.index(status) >= RUN_STATUSES.index(record["status"]),
                "bound run status regressed")
    bound = dict(record, state="BOUND", run_id=run_id, attempt=attempt, status=status)
    if bound != record:
        _persist(path, bound)
    return dict(state="EXISTING_RUN", run_id=run_id, attempt=attempt, status=status)


def local_gate5(directory, *, trust_path, checkout_head, checkout_tree, draft, receipt, signature,
                read_runs, producer=None):
    """Reserve and invoke once, or reconcile a persisted reservation.

    The caller supplies owner-protected trust_path outside the checkout and
    the current pins from the candidate checkout and an authorized Draft lookup.
    read_runs(key) returns the complete, verified local history for the key.
    producer(key, reservation_id) acknowledges with (run_id, attempt).
    """
    try:
        trust = _object(trust_path.read_bytes())
        key = _candidate_key(trust, checkout_head, checkout_tree, draft)
        freshness = _verify_source_review(trust, key, receipt, signature)
        require(directory.is_dir(), "existing single-authority directory required")
        path = directory / "first-candidate.json"
        with common.serialized_heavy_lock(directory / "first-candidate.lock"):
            record = _read_reservation(path, key)
            runs = read_runs(key.copy())
            _check_freshness(*freshness)
            require(isinstance(runs, list), "local run history unavailable")
            if record is None:
                require(not runs, "unreserved local run requires reconciliation")
                require(producer is not None, "no local reservation to reconcile")
                record = dict(key=key, reservation_id=secrets.token_hex(16), state="STARTING")
                _persist(path, record)
                ack = producer(key.copy(), record["reservation_id"])
                require(isinstance(ack, tuple) and len(ack) == 2, "producer acknowledgement unavailable")
                record = dict(record, ack=_run_identity(*ack))
                _persist(path, record)
                runs = read_runs(key.copy())
                _check_freshness(*freshness)
                require(isinstance(runs, list), "local run history unavailable")
            return _bind(path, record, runs)
    except Exception as exc:
        # A failed callback may already have started work. Preserve STARTING.
        return dict(state="HOLD", reason=str(exc) or type(exc).__name__)
