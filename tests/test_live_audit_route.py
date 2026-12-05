from contextlib import nullcontext
from types import SimpleNamespace

from sot.agent.loop import LiveAudit
from sot.agent.tools import schemas


def test_live_route_preserves_the_miss_and_offers_the_reviewed_workload(monkeypatch, tmp_path):
    ranked = [{"id": "unreviewed", "score": 0.8}]
    monkeypatch.setattr("sot.agent.loop.read_json", lambda _: [])
    monkeypatch.setattr("sot.agent.loop.catalog", lambda *args: [])
    monkeypatch.setattr("sot.agent.loop.route", lambda *args: ranked)
    case = {"pr": 1, "benchmark": "registered", "base": "base", "head": "head"}
    runner = SimpleNamespace(
        policy=None, repo=tmp_path,
        checkout=lambda *args: nullcontext(["base", "head"]),
        session=lambda *args: object(),
    )
    audit = LiveAudit(tmp_path, case, runner, None, None, None, SimpleNamespace(calls=[]), 10, 30)
    audit.pr = {"title": "PR", "body": "", "files": [], "diff": ""}
    audit.claim = {}
    assert audit.route_claim() == {
        "candidates": ranked, "eligible_benchmark": "registered",
        "routing_status": "reviewed_fallback",
    }
    schema = schemas(["checkout_worktrees"], case["benchmark"])[0]["function"]
    assert schema["parameters"]["properties"]["benchmark"]["enum"] == ["registered"]
    with audit.cleanup:
        assert audit.checkout_worktrees("registered")["benchmark"] == "registered"
