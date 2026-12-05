"""Run the registered PR audits sequentially and resume completed cases."""

import argparse
from pathlib import Path

from sie_sdk import InsufficientCreditsError, SpendLimitError

from sot.agent.guard import Guard
from sot.agent.loop import LiveAudit, select_planner
from sot.bench.runner import Runner
from sot.bench.stats import BATCH
from sot.cli import context, live_sie
from sot.github import GitHub
from sot.io import read_json
from sot.report.render import decision_for


def complete(raw):
    return raw["source"] == "live" and len(raw["ab"]) >= BATCH and len(raw["aa"]) >= BATCH


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pr", nargs="*", type=int, help="Only run these registered PR numbers")
    args = parser.parse_args()
    root, policy, log = context()
    (root / "work").mkdir(exist_ok=True)
    sie = live_sie(root)
    guard = Guard(policy, log, sie)
    runner = Runner(root, policy, guard)
    github = GitHub()
    planner = select_planner(sie)
    failures = []
    cases = [case for case in read_json(root / "cases/index.json") if case["reviewed"]]
    known = {case["pr"] for case in cases}
    if unknown := set(args.pr) - known:
        parser.error(f"unregistered PRs: {sorted(unknown)}")
    for case in cases:
        number = case["pr"]
        if args.pr and number not in args.pr:
            continue
        evidence = Path(root) / "results" / str(number) / "raw.json"
        if evidence.is_file() and complete(read_json(evidence)):
            print(f"NetworkX #{number} already has a saved live audit.", flush=True)
            continue
        print(f"Starting live audit for NetworkX #{number}.", flush=True)
        audit = LiveAudit(root, case, runner, guard, log, github, sie, 100, 480)

        def trace(messages, tools):
            message = planner(messages, tools)
            offered = {tool["function"]["name"] for tool in tools}
            selected = [call.get("function", {}).get("name") for call in message.get("tool_calls", [])]
            decisions = [name for name in selected if name in offered]
            if decisions:
                print(f"  Live SIE planner for #{number}: {', '.join(decisions)}", flush=True)
            return message

        try:
            raw = audit.run(trace)
            if not complete(raw):
                failures.append(number)
                print(f"  #{number}: incomplete timing evidence", flush=True)
                continue
            decision = decision_for(raw)
        except (InsufficientCreditsError, SpendLimitError):
            raise SystemExit(f"Live SIE credit or spend limit reached after starting #{number}.")
        except Exception as error:
            failures.append(number)
            print(f"  #{number} did not complete: {type(error).__name__}", flush=True)
        else:
            print(f"  #{number}: {decision['verdict']} · {len(raw['ab'])} A/B pairs · "
                  f"{raw['sie']['uncached_calls']} uncached SIE calls", flush=True)
    if failures:
        raise SystemExit(f"Unfinished audits: {failures}")


if __name__ == "__main__":
    main()
