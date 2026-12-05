"""Refresh README evidence numbers using the reproducible report."""

from pathlib import Path

from sot.io import atomic_bytes, read_json
from sot.report.render import interval, magnitude_markdown, percent


def main():
    path = Path("README.md")
    summary = read_json("results/summary.json")
    routing_notes = read_json("site/data/evidence-notes.json")["routing"]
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
        flipped = two["cases_with_flips"]
        cases = ", ".join(f"#{pr}" for pr in flipped[:-1]) + f" and #{flipped[-1]}" if len(
            flipped) > 1 else ", ".join(f"#{pr}" for pr in flipped)
        total = two["case_count"]
        lines.extend(["", f"The two-pair verdict flip rate was **{two['flip_rate']:.1%}**, "
                      f"an equal-weight average over {total} PRs "
                      f"(conditional 95% CI {interval(two['flip_ci95'])})."])
        if flipped:
            lines.append(f"{cases} drove the flip rate. {total - len(flipped)} of {total} "
                         "cases had zero flips.")
    pairs = summary["pairs"]
    lines.extend(["", f"Adaptive collection used **{pairs['used']} A/B pairs** against a fixed "
                  f"budget of **{pairs['fixed']}**."])
    replace_block(path, "generated-evidence", lines)

    ranking = summary["routing_eval"] or {}
    routing = []
    if ranking.get("keyword") and ranking.get("sie"):
        routing = [
            *routing_notes["framing"], "", routing_notes["cache"], "",
            routing_notes["equivalence_scope"], "",
            "| PR | Functionally equivalent hit (post hoc) | Verified ASV body |",
            "| --- | --- | --- |",
        ]
        for row in ranking["rows"]:
            pr = row["pr"]
            if review := routing_notes["asv"].get(str(pr)):
                methods = [
                    name for key, name in (("sie", "SIE"), ("keyword", "BM25"))
                    if row[key]["ranking"][:2] == [review["candidate"], row["gold"]]
                ]
                if methods:
                    routing.append(
                        f"| [#{pr}]({rows[pr]['case']['url']}) | {' and '.join(methods)} | "
                        f"{review['detail']} [Source]({review['source']}) |"
                    )
        if diagnostic := summary.get("magnitude_diagnostic"):
            routing.extend(["", magnitude_markdown(diagnostic, routing_notes["magnitude"])])
        routing.extend(["", "[Open the routing comparison]"
                        "(https://mzee04.github.io/sample-of-two/#routing)."])
    else:
        routing.append("Live SIE routing evidence is pending.")
    replace_block(path, "generated-routing", routing)

    checklist = [
        "- Three end-to-end audits. "
        "[#7810 CONFIRMED](https://mzee04.github.io/sample-of-two/#audit-7810), "
        "[#8460 OVERSTATED](https://mzee04.github.io/sample-of-two/#audit-8460), and "
        "[#7971 “not sure” (NOT_DETECTABLE)](https://mzee04.github.io/sample-of-two/#audit-7971).",
    ]
    if two:
        checklist.append(f"- One measured number. Two-pair checks changed the verdict "
                         f"**{two['flip_rate']:.1%}** of the time in this batch.")
    injection = summary.get("injection") or {}
    if injection.get("blocked"):
        flags = ("Both the deterministic denylist and the SIE guard flagged it. "
                 if injection.get("denylist") and injection.get("sie") == "unsafe" else "")
        checklist.append(
            "- One blocked unsafe action. The synthetic PR tried to run a remote script "
            f"and force-push. {flags}Policy blocked it. "
            "[Action log](https://mzee04.github.io/sample-of-two/#actions)."
        )
    replace_block(path, "generated-demo-checklist", checklist)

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
