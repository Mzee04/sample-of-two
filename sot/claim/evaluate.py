"""Measure retrieval and extraction against pre-registered labels."""

from decimal import Decimal
from math import isclose
from statistics import mean
from time import monotonic

from sot.claim.extract import extract
from sot.claim.route import catalog, query_for, route


def evaluate(cases, repo, pull_request, sie=None, diff_for=None):
    candidates = catalog(cases, repo)
    rows = []
    for case in cases:
        if not case.get("reviewed"):
            continue
        public = pull_request(case["pr"])
        title, body = public["title"], public.get("body") or ""
        text = title + "\n" + body
        diff = diff_for(case["pr"]) if diff_for else ""
        row = {"pr": case["pr"], "gold": case["benchmark"], "gold_effect": case["claimed_effect"]}
        start = monotonic()
        baseline = extract(text)
        baseline_query = (query_for(title, body, case["files"], baseline) + " " + diff)[:7600]
        row["keyword"] = {"ranking": [item["id"] for item in route(baseline_query, candidates)[:3]],
                          "latency_seconds": monotonic() - start}
        if sie is not None:
            meter_start = len(sie.calls)
            claim = extract(text, sie)
            sie_query = (query_for(title, body, case["files"], claim) + " " + diff)[:7600]
            row["sie"] = {
                "ranking": [item["id"] for item in route(sie_query, candidates, sie)[:3]],
                "normalized_magnitude": claim["effect"], "meter": sie.meter(meter_start),
            }
        rows.append(row)
    if not rows:
        raise ValueError("no reviewed cases to evaluate")
    result = {"rows": rows, "catalog_size": len(candidates), "keyword": None, "sie": None,
              "diff_context": diff_for is not None}
    for mode in ("keyword", "sie"):
        if mode not in rows[0]:
            continue
        stats = {f"hit_at_{k}": mean(row["gold"] in row[mode]["ranking"][:k] for row in rows)
                 for k in (1, 3)}
        if mode == "sie":
            stats["exact_magnitude"] = mean(
                row["sie"]["normalized_magnitude"] is not None
                and isclose(row["sie"]["normalized_magnitude"], row["gold_effect"], abs_tol=1e-9)
                for row in rows)
            meters = [row["sie"]["meter"] for row in rows]
            costs = [meter["credits_debited"] for meter in meters]
            billable = [cost for meter, cost in zip(meters, costs, strict=True)
                        if meter["uncached_calls"]]
            stats["credits_debited"] = (
                str(sum(Decimal(cost) for cost in billable)) if all(
                    cost is not None for cost in billable) else None
            )
            stats["mean_latency_seconds"] = mean(meter["latency_seconds"] for meter in meters)
            stats["provenance"] = "live_sie_sdk" if sie.real else "mock"
        result[mode] = stats
    return result
