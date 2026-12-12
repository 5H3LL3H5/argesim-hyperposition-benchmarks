"""One-host publication runner for the local Gate 5 reservation adapter."""

from scripts.release_archive_guard import require
from tools.review_workflows import v12_local_gate5 as gate5
from tools.review_workflows.v12_candidate_reservation import _persist


def local_publication(directory, *, checkout, trust_path, checkout_head, checkout_tree,
                      draft, receipt=None, signature=None, review_id=None,
                      verify_provider_review: gate5.ProviderReviewVerifier | None = None,
                      launch_gate=None, verify_active=None):
    """Start once through the adapter, or reconcile with launch_gate omitted.

    The owner launcher supplies a protected authority directory, a clean
    detached checkout, and independent current checkout and Draft observations
    as required by local_gate5. Preserve the directory, lock, reservation, run
    record and original Gate 5 output across restarts.
    The launcher supplies verify_provider_review for an owner-selected provider
    policy. This verifier runs before the reservation lock is acquired.

    The owner-authorized launch_gate(argv, cwd=checkout, run=run,
    record_run=record_run) checks the runtime pins and accepts exactly one job
    in a worker that keeps the checkout stable and does not hold the admission
    lock. After the worker has accepted the job, record_run("queued") or
    record_run("in_progress") durably records the start and returns the
    acknowledgement for launch_gate to return promptly. The worker records the
    actual result with record_run("completed", exit_code=code).

    verify_active(run) is a short readback from the worker or its supervisor.
    It returns True only when that candidate, reservation, run and attempt
    identify an accepted queued or active job. An unconfirmed unfinished
    record leaves the outcome unknown.

    A completed result locates the original stage and publication report.
    Gate 5 checks the produced bytes and the existing W10 handoff verifies
    their binding to that report. This wrapper records process status.
    """
    try:
        directory = directory.resolve(strict=True)
        checkout = checkout.resolve(strict=True)
        require(directory.is_dir() and checkout.is_dir(), "existing authority and checkout required")
        require(not directory.is_relative_to(checkout), "authority must be outside the checkout")
        if review_id is not None or verify_provider_review is not None:
            trust_path = trust_path.resolve(strict=True)
            require(not trust_path.is_relative_to(checkout), "provider policy must be outside the checkout")
    except (OSError, RuntimeError, ValueError) as exc:
        return dict(state="HOLD", reason=str(exc))

    history = directory / "first-candidate-run.json"
    stage = directory / "first-candidate-stage"
    gates_dir = directory / "first-candidate-gates"
    report = gates_dir / "publication_report.json"

    # Both callbacks execute under the adapter's reservation lock.
    def read_runs(key):
        try:
            run = gate5._object(history.read_bytes())
        except FileNotFoundError:
            require(not history.is_symlink(), "local Gate 5 run record is unavailable")
            return []
        require(run["key"] == key, "local Gate 5 run belongs to a different candidate key")
        if run["status"] in gate5.RUN_STATUSES[:2]:
            if verify_active is None or verify_active(run) is not True:
                # The worker may have finished between the read and verification.
                run = gate5._object(history.read_bytes())
                require(run["status"] == "completed",
                        "local Gate 5 outcome unknown; reconcile with operator")
        if run["conclusion"] == "success":
            require(stage.is_dir() and report.is_file(), "original Gate 5 stage or report unavailable")
        return [run]

    def produce(key, reservation_id):
        require(not any(path.exists() or path.is_symlink() for path in (stage, gates_dir)),
                "local Gate 5 stage and report directory must be unused")
        argv = ("python3", "scripts/run_quality_gates.py", "--gate", "publication",
                "--expected-edition", key["edition"], "--publication-stage", str(stage),
                "--output-dir", str(gates_dir))
        # There is only one run and attempt in this authority's lifetime.
        run = dict(key=key, reservation_id=reservation_id, run_id=1, attempt=1)

        def record_run(status, *, exit_code=None):
            if status == "completed":
                require(type(exit_code) is int, "local Gate 5 exit code unavailable")
                conclusion = "failure" if exit_code else "success"
            else:
                require(status in gate5.RUN_STATUSES[:2] and exit_code is None,
                        "local Gate 5 start status unavailable")
                conclusion = None
            _persist(history, dict(run, status=status, conclusion=conclusion))
            return run["run_id"], run["attempt"]

        return launch_gate(argv, cwd=checkout, run=dict(run, key=key.copy()), record_run=record_run)

    result = gate5.local_gate5(
        directory, trust_path=trust_path, checkout_head=checkout_head,
        checkout_tree=checkout_tree, draft=draft, receipt=receipt, signature=signature,
        review_id=review_id, verify_provider_review=verify_provider_review,
        read_runs=read_runs, producer=produce if launch_gate is not None and verify_active is not None else None,
    )
    if result.get("status") == "completed":
        result.update(publication_stage=str(stage), publication_report=str(report))
    return result
