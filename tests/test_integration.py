from pathlib import Path

import pytest

from sot.agent.audit_log import AuditLog
from sot.agent.guard import Guard
from sot.agent.policy import Policy
from sot.bench.runner import Runner, decide_raw
from sot.io import read_json

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.integration
def test_real_merged_workload(tmp_path):
    if not (ROOT / "work/networkx/.git").exists():
        pytest.skip("clone the full NetworkX history under work/networkx")
    cases = read_json(ROOT / "cases/index.json")
    case = next(item for item in cases if item["pr"] == 9002)
    policy = Policy(ROOT)
    runner = Runner(ROOT, policy, Guard(policy, AuditLog(tmp_path / "log")))
    with runner.checkout(case["base"], case["head"]) as paths:
        session = runner.session(paths, case["pr"], case["benchmark"], 10, 90)
        assert session.run_aa() == 10
        assert session.run_ab() == 10
        raw = session.raw()
        decision = decide_raw(raw, case["claimed_effect"])
        assert decision["matching_workload_output"]
        assert set(raw["warmups"]) == {"run_aa", "run_ab"}
