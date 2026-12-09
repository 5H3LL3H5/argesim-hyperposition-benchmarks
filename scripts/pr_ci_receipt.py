"""Read one completed GitHub PR run as point-in-time CI evidence. GET requests only."""
import argparse
import json
import re
import subprocess
import tempfile
import zipfile

REPO = "5H3LL3H5/argesim-hyperposition-benchmarks"
W09 = ".github/workflows/didactic-delta-review.yml"
WORKFLOWS = {W09, ".github/workflows/reference-suite.yml", ".github/workflows/studienbuch.yml"}


def api(path, *, output=None):
    cmd = ["gh", "api", "--hostname", "github.com", f"repos/{REPO}/{path}"]
    if output is None:
        return json.loads(subprocess.check_output(cmd))
    subprocess.run(cmd, stdout=output, check=True)


def checkout_commit(logs, jobs):
    # GitHub sometimes retains only the per-job log. Use the runner's checkout
    # step timestamps to isolate its git query from later repository commands.
    seen = set()
    for job in jobs:
        for step in job["steps"]:
            if step["name"] not in ("Run actions/checkout@v4", "Check out repository with history for W09 diff"):
                continue
            if step["conclusion"] != "success":
                raise ValueError("checkout did not complete successfully")
            pattern = rf"\d+_{re.escape(job['name'])}\.txt"
            files = [entry for entry in logs.infolist() if re.fullmatch(pattern, entry.filename)]
            if len(files) != 1:
                raise ValueError("job log missing or ambiguous")
            start = step["started_at"][:19].encode()
            end = step["completed_at"][:19].encode()
            matches = []
            in_checkout = awaiting_sha = False
            with logs.open(files[0]) as stream:
                for raw in stream:
                    stamp, _, line = raw.rstrip().partition(b" ")
                    if not start <= stamp[:19] <= end:
                        continue
                    if line.startswith(b"##[group]Run "):
                        in_checkout = line == b"##[group]Run actions/checkout@v4"
                    if in_checkout and awaiting_sha and re.fullmatch(rb"[0-9a-f]{40}", line):
                        matches.append(line.decode("ascii"))
                    awaiting_sha = in_checkout and line == b"[command]/usr/bin/git log -1 --format=%H"
            if len(matches) != 1:
                raise ValueError("checkout commit missing or ambiguous")
            seen.update(matches)
    if len(seen) != 1:
        raise ValueError("missing or inconsistent checkout commits")
    return seen.pop()


def receipt(pr, run, latest, merge, parents, attempt):
    links = [p for p in run["pull_requests"] if p["number"] == pr["number"]]
    if (len(links) != 1 or run["event"] != "pull_request" or run["path"] not in WORKFLOWS
            or run["repository"]["full_name"] != REPO or pr["base"]["repo"]["full_name"] != REPO):
        raise ValueError("run does not identify this PR, repository and workflow")
    link = links[0]
    if (pr["state"] != "open" or run["head_sha"] != link["head"]["sha"]
            or link["head"]["sha"] != pr["head"]["sha"] or link["base"]["sha"] != pr["base"]["sha"]
            or merge != pr["merge_commit_sha"] or parents != [pr["base"]["sha"], pr["head"]["sha"]]):
        raise ValueError("PR head, base or checkout merge is stale")
    if (latest["id"] != run["id"] or latest["run_attempt"] != attempt or run["run_attempt"] != attempt
            or latest["status"] != "completed" or run["status"] != "completed"
            or not run["conclusion"] or latest["conclusion"] != run["conclusion"]):
        raise ValueError("workflow run or attempt is superseded or incomplete")
    return dict(repository=REPO, pr=pr["number"], pr_head=run["head_sha"], pr_base=link["base"]["sha"],
                checkout_merge=merge, workflow=run["path"], run_id=run["id"], attempt=attempt,
                result=run["conclusion"], scope="impact_analysis_only" if run["path"] == W09 else "ci_only")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--run", required=True, type=int)
    parser.add_argument("--attempt", required=True, type=int)
    args = parser.parse_args()
    run = api(f"actions/runs/{args.run}")
    if run["run_attempt"] != args.attempt or run["status"] != "completed":
        raise ValueError("requested attempt is superseded or incomplete")
    attempt = f"actions/runs/{args.run}/attempts/{args.attempt}"
    jobs = api(f"{attempt}/jobs?per_page=100")
    if len(jobs["jobs"]) != jobs["total_count"]:
        raise ValueError("incomplete job metadata")
    with tempfile.TemporaryFile() as logs:
        api(f"{attempt}/logs", output=logs)
        with zipfile.ZipFile(logs) as archive:
            merge = checkout_commit(archive, jobs["jobs"])
    parents = [p["sha"] for p in api(f"git/commits/{merge}")["parents"]]
    pr = api(f"pulls/{args.pr}")
    runs = api(f"actions/workflows/{run['workflow_id']}/runs?event=pull_request&head_sha={pr['head']['sha']}&per_page=100")
    for latest in runs["workflow_runs"]:
        if not latest["pull_requests"]:
            raise ValueError("cannot attribute a newer workflow run to a PR")
        if any(p["number"] == args.pr for p in latest["pull_requests"]):
            break
    else:
        raise ValueError("latest run for this PR unavailable")
    print(json.dumps(receipt(pr, run, latest, merge, parents, args.attempt), sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc))
