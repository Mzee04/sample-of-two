"""Mine public NetworkX PRs and bind reviewed workloads to their landed commit pairs."""

import argparse
import re
import subprocess
from datetime import date, timedelta
from pathlib import Path

from sot.agent.policy import SHA
from sot.claim.extract import normalize
from sot.github import GitHub
from sot.io import read_json, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cached-prs", type=Path, help="Directory containing GitHub API responses")
    parser.add_argument("--limit", type=int, default=15)
    parser.add_argument("--since", default=(date.today() - timedelta(days=3 * 365)).isoformat())
    args = parser.parse_args()
    root = Path.cwd()
    repo = root / "work/networkx"
    labels = read_json(root / "cases/labels.json")
    if args.cached_prs:
        items = []
        for number in labels:
            cached = args.cached_prs / f"{number}.json"
            if cached.exists():
                items.append(read_json(cached))
    else:
        client = GitHub()
        items = [client.pr(number) for number in labels if (root / "cases" / number).exists()]
        if len(items) < args.limit:
            known = {item["number"] for item in items}
            items.extend(item for item in client.candidates(args.since, args.limit)
                         if item["number"] not in known)
    cases = []
    for pr in items:
        number = pr["number"]
        if not pr["merged_at"] or pr["merged_at"][:10] < args.since:
            continue
        body = pr.get("body") or ""
        reviewed = labels.get(str(number))
        metadata = {
            "pr": number, "title": pr["title"], "url": pr["html_url"], "merged_at": pr["merged_at"],
            "author_head": pr["head"]["sha"], "github_base": pr["base"]["sha"],
        }
        if not reviewed:
            metadata.update(reviewed=False, claim_text=pr["title"])
            cases.append(metadata)
            continue
        benchmark, magnitude, workload, reproduction = reviewed
        head = pr["merge_commit_sha"]
        if not SHA.fullmatch(head):
            raise ValueError(f"no landed revision for PR {number}")
        base = subprocess.check_output(
            ["git", "rev-parse", f"{head}^1"], cwd=repo, text=True).strip()
        subprocess.run(["git", "merge-base", "--is-ancestor", head, "HEAD"],
                       cwd=repo, check=True, capture_output=True)
        files = subprocess.check_output(
            ["git", "diff", "--name-only", base, head], cwd=repo, text=True).splitlines()
        proof_excerpt = next((line.strip() for line in body.splitlines()
                              if benchmark in line and re.search(r"\d", line)), None)
        metadata.update(
            reviewed=True, base=base, head=head, benchmark=benchmark, claim_text=(
                f"{pr['title']} — {magnitude} for {workload}"),
            magnitude=magnitude, claimed_effect=normalize(magnitude), workload=workload,
            reproduction=reproduction, proof_excerpt=proof_excerpt, files=files,
            snippet=f"cases/{number}/snippet.py",
        )
        cases.append(metadata)
    write_json(root / "cases/index.json", sorted(cases[:args.limit], key=lambda case: case["pr"]))
    print(f"Wrote {min(len(cases), args.limit)} merged PR candidates.")


if __name__ == "__main__":
    main()
