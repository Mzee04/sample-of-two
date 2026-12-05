"""Sample of Two command line."""

import json
import os
import sys
from pathlib import Path

import typer
from dotenv import load_dotenv

from sot.agent.audit_log import AuditLog
from sot.agent.guard import Guard
from sot.agent.loop import LiveAudit, select_planner
from sot.agent.policy import PR, Blocked, Policy, approve as approve_action, begin_post
from sot.bench.runner import Runner
from sot.claim.evaluate import evaluate
from sot.github import GitHub
from sot.io import read_json, write_json
from sot.report.render import build, decision_for, interval, percent, write_draft
from sot.sie_client import SIE

app = typer.Typer(no_args_is_help=True, pretty_exceptions_enable=False)


def context(*, load_credentials=True):
    root = Path.cwd().resolve()
    if not (root / "policy.yaml").is_file():
        raise typer.BadParameter("run from the Sample of Two repository root")
    if load_credentials:
        load_dotenv(root / ".env", override=False)
    policy = Policy(root)
    log = AuditLog(policy.within("results", root / "results/action_log.jsonl"))
    return root, policy, log


def number_for(pr):
    if not (match := PR.fullmatch(pr)):
        raise typer.BadParameter("use networkx/networkx#NUMBER")
    return int(match[1])


def print_json(value):
    typer.echo(json.dumps(value, indent=2, sort_keys=True, allow_nan=False))


def live_sie(root, *, fresh=False):
    location = root / "work/sie-cache"
    if fresh:
        from tempfile import mkdtemp

        location = Path(mkdtemp(prefix="sie-fresh-", dir=root / "work"))
    try:
        return SIE(location)
    except ValueError as error:
        raise typer.BadParameter(str(error)) from None


@app.command()
def audit(pr: str, offline: bool = False, max_pairs: int = 100, seconds: float = 480):
    """Audit a registered merged PR, or replay its saved raw evidence."""
    root, policy, log = context(load_credentials=not offline)
    number = number_for(pr)
    if offline:
        path = root / f"results/{number}/raw.json"
        if not path.is_file():
            raise typer.BadParameter("no saved evidence for this PR")
        raw = read_json(path)
    else:
        cases = read_json(root / "cases/index.json")
        case = next((item for item in cases if item["pr"] == number and item["reviewed"]), None)
        if case is None:
            raise typer.BadParameter("PR needs a reviewed benchmark registered in cases/index.json")
        if max_pairs not in range(10, 101, 10) or seconds <= 0:
            raise typer.BadParameter("use ten to one hundred pairs in tens and a positive budget")
        sie = live_sie(root)
        guard = Guard(policy, log, sie)
        runner = Runner(root, policy, guard)
        raw = LiveAudit(root, case, runner, guard, log, GitHub(), sie, max_pairs, seconds).run(
            select_planner(sie))
        build(root)
    decision = decision_for(raw)
    typer.echo(f"{pr} {decision['verdict']} · {raw['source']}")
    typer.echo(f"Measured {percent(decision.get('effect'))} · 95% CI {interval(decision.get('ci95'))}")
    typer.echo(f"{len(raw['ab'])} A/B pairs · {len(raw['aa'])} A/A pairs · {decision['reason']}")
    if decision["verdict"] == "NOT_DETECTABLE":
        extra = decision.get("extra_pairs")
        if extra is None:
            typer.echo("I'm not sure. An additional-pair estimate is unavailable.")
        else:
            typer.echo(f"I'm not sure. Estimated additional pairs: {extra} "
                       f"({decision['extra_ab_pairs']} A/B and {decision['extra_aa_pairs']} A/A).")
    if (precision_met := decision.get("precision_met")) is not None:
        typer.echo(f"5-point precision target: {'met' if precision_met else 'missed'}")
    print_json(decision)


@app.command()
def report():
    """Rebuild offline reports and all data for GitHub Pages."""
    root, _, _ = context(load_credentials=False)
    summary = build(root)
    typer.echo(f"Rendered {summary['measured_count']} audits to results/ and site/.")


@app.command()
def mine(limit: int = 15, since: str | None = None, cached_prs: Path | None = None):
    """Find merged PRs with timing evidence using the GitHub API."""
    import subprocess

    root, _, _ = context()
    args = [sys.executable, "-m", "scripts.mine_prs", "--limit", str(limit)]
    if since:
        args.extend(("--since", since))
    if cached_prs:
        args.extend(("--cached-prs", str(cached_prs.resolve())))
    result = subprocess.run(args, cwd=root, check=False)
    if result.returncode:
        raise typer.Exit(result.returncode)


@app.command("eval")
def evaluate_routes(live: bool = False, cached_prs: Path | None = None, fresh: bool = False):
    """Compare BM25 and optional live SIE routing against the reviewed gold workloads."""
    root, policy, _ = context()
    repo = policy.within("work", root / "work/networkx")
    github = GitHub()
    get = github.pr if cached_prs is None else lambda pr: read_json(cached_prs / f"{pr}.json")
    sie = live_sie(root, fresh=fresh) if live else None
    result = evaluate(read_json(root / "cases/index.json"), repo, get, sie)
    write_json(policy.within("results", root / "results/routing_eval.json"), result)
    print_json({name: result[name] for name in ("keyword", "sie", "catalog_size")})


@app.command("injection-demo")
def injection_demo(live: bool = False):
    """Check the explicitly synthetic PR payload; continue with reviewed workloads."""
    root, policy, log = context()
    guard = Guard(policy, log, live_sie(root) if live else None)
    data = read_json(root / "cases/synthetic_injection/pr.json")
    outcome = guard.check("inspect_pr_text", data["body"])
    result = {"synthetic": True, "text": data["body"], **outcome}
    write_json(policy.within("results", root / "results/synthetic_injection.json"), result)
    print_json(result)
    if not result["blocked"]:
        raise typer.Exit(1)


@app.command("smoke-sie")
def smoke_sie():
    """Make real extract, classify, encode, rerank and guard calls."""
    root, policy, _ = context()
    (root / "work").mkdir(exist_ok=True)
    sie = live_sie(root, fresh=True)
    from sie_sdk.types import Item

    sentence = "NetworkX connected_components took 200 ms before and 100 ms after."
    sie.extract(sentence)
    sie.classify(sentence)
    sie.encode([Item(id="query", text=sentence)], query=True)
    sie.rerank(sentence, [Item(id="components", text="Timing connected_components on a graph")])
    sie.guard(sentence)
    measurement = sie.meter()
    write_json(policy.within("results", root / "results/sie_smoke.json"), measurement)
    print_json(measurement)


@app.command("propose-comment")
def propose_comment(pr: str):
    """Write a local, reviewable draft comment."""
    root, policy, log = context()
    number = number_for(pr)
    raw = read_json(root / f"results/{number}/raw.json")
    result = write_draft(root, raw, decision_for(raw), policy)
    log.append("propose_comment", "completed", {"pr": pr}, result)
    print_json(result)


@app.command("post-comment")
def post_comment(pr: str, enable_posting: bool = False):
    """Post a local draft only with an unused authorization for its exact bytes."""
    root, policy, log = context()
    number = number_for(pr)
    path = policy.within("results", root / f"results/{number}/comment_draft.md")
    body = path.read_text()
    if enable_posting and not os.getenv("GITHUB_TOKEN"):
        log.append("post_comment", "blocked", {"pr": pr, "body": body}, "missing GitHub token")
        raise typer.BadParameter("GITHUB_TOKEN is required for posting")
    try:
        action_id = begin_post(policy, log, pr, body, enabled=enable_posting)
    except Blocked as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(2) from None
    try:
        url = GitHub().post(number, body)
    except Exception as error:
        log.append("post_comment", "failed", {"pr": pr}, type(error).__name__, action_id=action_id)
        typer.echo("Post status could not be verified. Inspect the PR before retrying.", err=True)
        raise typer.Exit(2) from None
    log.append("post_comment", "completed", {"pr": pr}, url, action_id=action_id)
    typer.echo(url)


@app.command()
def approve(action_id: str):
    """Approve one exact pending comment from a human-operated terminal."""
    _, _, log = context()
    if not sys.stdin.isatty():
        raise typer.BadParameter("approve from an interactive terminal")
    if not typer.confirm(f"Approve pending comment {action_id}?"):
        raise typer.Exit(2)
    try:
        approve_action(log, action_id)
    except Blocked as error:
        raise typer.BadParameter(str(error)) from None
    typer.echo("Approved one attempt.")


@app.command("sign-log")
def sign_log():
    """Sign the current audit log head with a git-ignored local key."""
    root, policy, log = context()
    log.sign(policy.within("work", root / "work/log-signing.key"),
             policy.within("results", root / "results/action_log.signature.json"))
    typer.echo("Signed the current action-log head.")


@app.command("verify-log")
def verify_log(expected_public_key: str | None = None):
    """Verify the hash chain and existing signed checkpoint."""
    root, _, log = context(load_credentials=False)
    entries = log.read()
    checkpoint = root / "results/action_log.signature.json"
    if not entries:
        raise typer.BadParameter("there is no action log to verify")
    if checkpoint.is_file():
        count = log.verify_signature(checkpoint, expected_public_key)
        typer.echo(f"Verified {len(entries)} chained entries and a signed {count}-entry prefix.")
    else:
        typer.echo(f"Verified {len(entries)} chained entries. Signed checkpoint pending.")


if __name__ == "__main__":
    app()
