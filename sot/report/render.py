"""Render public evidence from raw measurements, with no provider calls."""

from pathlib import Path
from statistics import mean, median

import numpy as np

from sot.agent.audit_log import AuditLog
from sot.bench.runner import BenchmarkError, decide_raw
from sot.bench.stats import BATCH, mini_experiment
from sot.io import atomic_bytes, read_json, write_json

HERO_ORDER = ("CONFIRMED", "OVERSTATED", "NOT_DETECTABLE")


def percent(value, precision=1):
    return "—" if value is None else f"{value:+.{precision}%}"


def interval(values):
    return "—" if values is None else f"[{percent(values[0])}, {percent(values[1])}]"


def write_draft(root, raw, decision, policy):
    case = raw["case"]
    body = (
        "Sample of Two audit\n\n"
        f"Verdict: {decision['verdict']}. "
        f"Elapsed-time reduction: {percent(decision.get('effect'))} "
        f"(95% interval {interval(decision.get('ci95'))}).\n\n"
        f"Reviewed workload: `{case['benchmark']}`. A/B pairs: {len(raw['ab'])}. "
        f"A/A control pairs: {len(raw['aa'])}.\n\n"
        f"Base: `{case['base']}`. Head: `{case['head']}`. "
        "These measurements apply to the specified workload and host.\n"
    )
    path = policy.within("results", Path(root) / f"results/{case['pr']}/comment_draft.md")
    atomic_bytes(path, body.encode())
    return {"draft": str(path.relative_to(root)), "posted": False}


def report_precision(value):
    if isinstance(value, float):
        return round(value, 12)
    if isinstance(value, list):
        return [report_precision(item) for item in value]
    if isinstance(value, dict):
        return {key: report_precision(item) for key, item in value.items()}
    return value


def decision_for(raw):
    try:
        return report_precision(decide_raw(raw, raw["case"]["claimed_effect"]))
    except BenchmarkError as error:
        return {"verdict": "NOT_DETECTABLE", "reason": str(error), "precision_met": None,
                "matching_workload_output": None, "extra_pairs": None}


def magnitude_diagnostic(evaluation):
    if not evaluation or not evaluation.get("sie"):
        return None
    rows = evaluation["rows"]
    errors = [
        abs(row["sie"]["normalized_magnitude"] - row["gold_effect"])
        for row in rows if row["sie"]["normalized_magnitude"] is not None
    ]
    return {
        "case_count": len(rows),
        "extracted": len(errors),
        "missing": len(rows) - len(errors),
        "within_five_points": sum(error <= 0.05 for error in errors),
        "mean_absolute_error": mean(errors) if errors else None,
        "median_absolute_error": median(errors) if errors else None,
    }


def magnitude_markdown(diagnostic, note):
    total = diagnostic["case_count"]
    within = diagnostic["within_five_points"]
    text = (
        f"SIE magnitude extraction was missing in {diagnostic['missing']}/{total} cases and "
        f"within 5 percentage points of the reviewed value in {within}/{total}."
    )
    if diagnostic["extracted"]:
        mean_error = diagnostic["mean_absolute_error"] * 100
        median_error = diagnostic["median_absolute_error"] * 100
        text += (
            f" Across {diagnostic['extracted']} extracted values, the mean absolute error was "
            f"{mean_error:.1f} percentage points and the median was {median_error:.1f} points."
        )
    return text + (" " + note if note else "")


def build(root):
    root = Path(root)
    results, site = root / "results", root / "site"
    notes_path = site / "data/evidence-notes.json"
    notes = read_json(notes_path) if notes_path.is_file() else {}
    cases = read_json(root / "cases/index.json")
    output, resampled = [], []
    for case in cases:
        pr = case["pr"]
        reading = results / str(pr) / "raw.json"
        if not reading.exists():
            output.append({"case": case, "status": "pending"})
            continue
        raw = read_json(reading)
        if raw["case"] != case:
            raise ValueError(f"reviewed metadata changed for PR {pr}")
        decision = decision_for(raw)
        record = {"case": case, "status": "measured", "decision": decision,
                  "pairs": len(raw["ab"]), "control_pairs": len(raw["aa"]),
                  "stop_reason": raw["stop_reason"], "source": raw["source"], "sie": raw["sie"],
                  "route": raw.get("routes"), "routing_status": raw.get("routing_status")}
        author_trials = site / f"data/{pr}-author-method.json"
        if author_trials.is_file():
            trials = read_json(author_trials)
            if any(trials[role]["sha"] != case[role] for role in ("base", "head")):
                raise ValueError(f"author-method revisions differ from audit for PR {pr}")
            base, head = (mean(sorted(trials[role]["trials_seconds"])[:trials["top_trials"]])
                          for role in ("base", "head"))
            record["author_method"] = {
                "base_seconds": base, "head_seconds": head, "effect": 1 - head / base,
            }
        if len(raw["ab"]) >= BATCH and decision.get("matching_workload_output"):
            record["two_run"], samples = mini_experiment(
                [row["seconds"] for row in raw["ab"]], decision, case["claimed_effect"], seed=pr)
            resampled.append(samples)
        ab = [row["seconds"] for row in raw["ab"]]
        aa = [row["seconds"] for row in raw["aa"]]
        write_json(site / f"data/{pr}.json", {
            "ab": ab, "aa": aa, "host": raw["host"], "warmups": raw["warmups"],
            "proofs": sorted({proof for row in raw["ab"] for proof in row["proofs"]}),
        })
        case_report = (
            f"# NetworkX #{pr}\n\n{case['claim_text']}\n\n"
            f"**{decision['verdict']}**. {decision['reason']}.\n\n"
            f"Measured {percent(decision.get('effect'))} with 95% interval "
            f"{interval(decision.get('ci95'))}. "
            f"Collected {len(ab)} A/B pairs and {len(aa)} A/A pairs.\n\n"
        )
        if context := notes.get("cases", {}).get(str(pr)):
            case_report += "## Interpreting this audit\n\n"
            case_report += "\n\n".join(context)
            if check := record.get("author_method"):
                case_report += (
                    f"\n\nLocal author-method check: {check['base_seconds']:.3f} s base, "
                    f"{check['head_seconds']:.3f} s head, "
                    f"{percent(check['effect'])} elapsed-time reduction. "
                    f"[Trial timings](https://mzee04.github.io/sample-of-two/data/"
                    f"{pr}-author-method.json)"
                )
            case_report += f"\n\n[Author's mini-benchmark]({case['url']})\n"
        else:
            case_report += f"{case['reproduction']}\n"
        atomic_bytes(results / f"{pr}/report.md", case_report.encode())
        output.append(record)
    measured = [record for record in output if record["status"] == "measured"]
    eligible = [row for row in measured if row["decision"].get("matching_workload_output")]
    heroes = []
    for verdict in HERO_ORDER:
        matches = [row for row in eligible if row["decision"]["verdict"] == verdict]
        if verdict == "NOT_DETECTABLE":
            matches.sort(key=lambda row: (row["decision"].get("extra_pairs") is None, row["case"]["pr"]))
        if matches:
            heroes.append(matches[0]["case"]["pr"])
    two_run = None
    if resampled:
        agreement = np.mean([row["two_run"]["agreement"] for row in measured if "two_run" in row])
        two_run = {"agreement": float(agreement), "flip_rate": 1 - float(agreement),
                   "flip_ci95": np.quantile(1 - np.mean(resampled, axis=0), [0.025, 0.975]).tolist(),
                   "case_count": len(resampled),
                   "cases_with_flips": [row["case"]["pr"] for row in measured
                                        if row.get("two_run", {}).get("flip_rate", 0) > 0]}
    evaluation_path = results / "routing_eval.json"
    evaluation = read_json(evaluation_path) if evaluation_path.is_file() else None
    size = results / "repo_size.json"
    injection = results / "synthetic_injection.json"
    summary = {
        "cases": output, "heroes": heroes, "case_count": len(output),
        "measured_count": len(measured),
        "live_audit_count": sum(row["source"] == "live" for row in measured),
        "reviewed_fallback_count": sum(row.get("routing_status") == "reviewed_fallback"
                                       for row in measured),
        "two_run": two_run,
        "pairs": {"used": sum(row["pairs"] for row in measured), "fixed": 100 * len(measured)},
        "routing_eval": evaluation,
        "magnitude_diagnostic": magnitude_diagnostic(evaluation),
        "repo_size": read_json(size) if size.is_file() else None,
        "injection": read_json(injection) if injection.is_file() else None,
    }
    summary = report_precision(summary)
    write_json(results / "summary.json", summary)
    write_json(site / "data/summary.json", summary)
    log = results / "action_log.jsonl"
    if log.is_file():
        # Read and validate the full chain, then emit a snapshot for the viewer.
        records = AuditLog(log).read()
        checkpoint = results / "action_log.signature.json"
        signed = read_json(checkpoint) if checkpoint.exists() else None
        covered = AuditLog(log).verify_signature(checkpoint) if signed else None
        write_json(site / "data/actions.json", {"entries": records, "signature": signed,
                                                "signed_entries": covered})
    atomic_bytes(results / "summary.md", markdown(summary, notes.get("routing", {})).encode())
    return summary


def markdown(summary, routing_notes=None):
    lines = ["# Sample of Two · evidence", "",
             f"{summary['measured_count']} of {summary['case_count']} mined PR workloads measured.",
             f"Live SIE audits completed {summary['live_audit_count']}. "
             f"Reviewed workload fallbacks after an SIE miss {summary['reviewed_fallback_count']}.",
             "", "| PR | Benchmark | Claimed | Measured (95% CI) | Verdict | A/B pairs |",
             "| --- | --- | ---: | --- | --- | ---: |"]
    for row in summary["cases"]:
        case = row["case"]
        title = f"[#{case['pr']}]({case['url']})"
        decision = row.get("decision", {})
        label = decision.get("verdict", "Pending")
        lines.append(
            f"| {title} | `{case.get('benchmark', 'pending')}` | "
            f"{percent(case.get('claimed_effect'))} | {percent(decision.get('effect'))} "
            f"{interval(decision.get('ci95'))} | {label} | {row.get('pairs', '—')} |")
    lines.extend(["", "## Sample of Two", ""])
    if mini := summary["two_run"]:
        lines.append(
            f"The two-pair point verdict disagreed with the full verdict in {mini['flip_rate']:.1%} "
            f"of the mini-experiments (equal weight per case, conditional bootstrap "
            f"95% CI {interval(mini['flip_ci95'])}).")
    pairs = summary["pairs"]
    lines.append(f"Adaptive A/B pairs used {pairs['used']} of {pairs['fixed']} in the fixed budget.")
    lines.extend(["", "## Routing, extraction, and spend", ""])
    ranking = summary["routing_eval"] or {}
    for name, label in (("keyword", "BM25"), ("sie", "SIE")):
        value = ranking.get(name)
        if value:
            lines.append(
                f"- {label} strict Hit@1 {value['hit_at_1']:.1%}, Hit@3 {value['hit_at_3']:.1%}."
            )
        else:
            lines.append(f"- {label} evaluation pending.")
    if ranking.get("sie"):
        lines.append(f"- Evaluation credits debited {ranking['sie'].get('credits_debited') or 'unreported'}.")
        if diagnostic := summary.get("magnitude_diagnostic"):
            lines.extend(["", magnitude_markdown(diagnostic, (routing_notes or {}).get("magnitude"))])
    else:
        lines.append("- Live SIE spend and latency are unmeasured.")
    return "\n".join(lines) + "\n"
