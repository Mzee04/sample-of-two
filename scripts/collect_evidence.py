"""Run the reviewed cases serially on one host, without requiring model access."""

import argparse
from pathlib import Path

from sot.agent.audit_log import AuditLog
from sot.agent.guard import Guard
from sot.agent.policy import Policy
from sot.bench.runner import Runner, decide_raw
from sot.bench.stats import INCONCLUSIVE_VERDICTS
from sot.io import read_json, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", nargs="*", type=int)
    parser.add_argument("--max-pairs", type=int, default=100)
    parser.add_argument("--seconds", type=int, default=480)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    root = Path.cwd()
    policy = Policy(root)
    log = AuditLog(policy.within("results", root / "results/action_log.jsonl"))
    guard = Guard(policy, log)
    runner = Runner(root, policy, guard)
    for case in read_json(root / "cases/index.json"):
        pr = case["pr"]
        if args.cases and pr not in args.cases:
            continue
        output = policy.within("results", root / f"results/{pr}/raw.json")
        if args.resume and output.exists():
            continue
        with runner.checkout(case["base"], case["head"]) as paths:
            session = runner.session(
                paths, pr, case["benchmark"], args.max_pairs, args.seconds)
            session.run_aa()
            while not session.reason and len(session.ab) < args.max_pairs:
                session.run_ab()
                if len(session.ab) >= 10 and len(session.aa) >= 2:
                    decision = decide_raw(session.raw(), case["claimed_effect"])
                    if decision["verdict"] not in INCONCLUSIVE_VERDICTS:
                        session.reason = "decisive"
            if not session.reason:
                session.reason = "pair_budget"
            raw = session.raw() | {"case": case, "source": "reviewed_offline", "sie": None}
            write_json(output, raw)
            if len(session.ab) >= 2 and len(session.aa) >= 2:
                decision = decide_raw(raw, case["claimed_effect"])
                log.append("decide", "completed", {"pr": pr}, decision)
                print(pr, len(session.ab), decision["verdict"], decision["effect"],
                      decision["ci95"], decision["reason"], flush=True)
            else:
                print(pr, "incomplete timing sample", session.reason, flush=True)


if __name__ == "__main__":
    main()
