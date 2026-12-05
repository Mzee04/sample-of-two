"""A worker with exactly one timed invocation and a post-timing correctness digest."""

import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path
from time import perf_counter

import networkx as nx


def main():
    pr, workload, cpu = sys.argv[1:]
    if not pr.isdigit() or not workload.isidentifier():
        raise ValueError("invalid worker input")
    if int(cpu) and hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, {int(cpu) - 1})
    checkout = Path(os.environ["SOT_CHECKOUT"]).resolve()
    if not Path(nx.__file__).resolve().is_relative_to(checkout):
        raise RuntimeError("NetworkX was not imported from the pinned checkout")
    source = Path(__file__).resolve().parents[2] / "cases" / pr / "snippet.py"
    spec = importlib.util.spec_from_file_location("reviewed_workload", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    prepare, check = module.WORKLOADS[workload]
    task = prepare(nx)
    start = perf_counter()
    output = task()
    elapsed = perf_counter() - start
    proof = hashlib.sha256(json.dumps(
        check(output), sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()).hexdigest()
    print(json.dumps({"seconds": elapsed, "proof": proof}))


if __name__ == "__main__":
    main()
