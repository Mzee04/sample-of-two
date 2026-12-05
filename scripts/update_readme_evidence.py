"""Refresh README evidence numbers using the reproducible report."""

from pathlib import Path

from sot.io import atomic_bytes, read_json
from sot.report.render import interval, percent


def main():
    path = Path("README.md")
    summary = read_json("results/summary.json")
    rows = {row["case"]["pr"]: row for row in summary["cases"]}
    lines = [
        f"The benchmark batch measured **{summary['measured_count']} of {summary['case_count']}** "
        f"reviewed PR workloads. The pinned NetworkX checkout contains "
        f"**{summary['repo_size']['lines']:,}** tracked text lines.",
        "",
        "| Demo case | Author's reduction | Measured reduction (95% CI) | A/B pairs |",
        "| --- | ---: | --- | ---: |",
    ]
    if summary.get("live_audit_count"):
        lines[1:1] = [f"**{summary['live_audit_count']} live SIE audits** completed. "
                      f"**{summary['reviewed_fallback_count']}** used a reviewed workload fallback "
                      "after SIE missed the registered workload."]
    for pr in summary["heroes"]:
        row = rows[pr]
        decision = row["decision"]
        lines.append(f"| [#{pr}]({row['case']['url']}) {decision['verdict']} | "
                     f"{percent(row['case']['claimed_effect'])} | {percent(decision['effect'])} "
                     f"{interval(decision['ci95'])} | {row['pairs']} |")
    two = summary["two_run"]
    if two:
        lines.extend(["", f"Two-pair checks changed the verdict **{two['flip_rate']:.1%}** of the "
                      f"time in this batch (conditional 95% CI {interval(two['flip_ci95'])})."])
    pairs = summary["pairs"]
    lines.extend(["", f"Adaptive collection used **{pairs['used']} A/B pairs** against a fixed "
                  f"budget of **{pairs['fixed']}**."])
    ranking = summary["routing_eval"] or {}
    if bm := ranking.get("keyword"):
        lines.extend(["", f"BM25 routing achieved **{bm['hit_at_1']:.1%} hit@1** and "
                      f"**{bm['hit_at_3']:.1%} hit@3**."])
    if live := ranking.get("sie"):
        lines.append(f"Live SIE achieved **{live['hit_at_1']:.1%} hit@1** and "
                     f"**{live['hit_at_3']:.1%} hit@3**. The comparison scores "
                     "the original rankings before any reviewed workload fallback.")
    else:
        lines.append("Live SIE routing, spend, and head-to-head benefit are unmeasured. "
                     "The saved timing runs use the reviewed offline runner.")
    replace_block(path, "generated-evidence", lines)

    cues = []
    for pr in summary["heroes"]:
        row = rows[pr]
        decision = row["decision"]
        cues.append(
            f"- **{decision['verdict']}** [NetworkX #{pr}]({row['case']['url']}) "
            f"measured {percent(decision['effect'])} with 95% CI {interval(decision['ci95'])}."
        )
        if decision["verdict"] == "NOT_DETECTABLE" and decision.get("extra_pairs") is not None:
            cues.append(
                f"  Projected extension is {decision['extra_pairs']} pairs "
                f"({decision['extra_ab_pairs']} A/B and {decision['extra_aa_pairs']} A/A)."
            )
    if two:
        cues.append(f"- Two-pair verdict flips **{two['flip_rate']:.1%}**.")
    if ranking.get("keyword"):
        cues.append(f"- BM25 hit@1 **{ranking['keyword']['hit_at_1']:.1%}**.")
    if ranking.get("sie"):
        cues.append(f"- Live SIE hit@1 **{ranking['sie']['hit_at_1']:.1%}**.")
    else:
        cues.append("- Live SIE is unmeasured. Use the offline branch of the recording script.")
    replace_block(Path("docs/DEMO_SCRIPT.md"), "generated-cues", cues)


def replace_block(path, marker, lines):
    start, end = f"<!-- {marker}:start -->", f"<!-- {marker}:end -->"
    before, remaining = path.read_text().split(start, 1)
    _, after = remaining.split(end, 1)
    atomic_bytes(path, (before + start + "\n" + "\n".join(lines) + "\n" + end + after).encode())


if __name__ == "__main__":
    main()
