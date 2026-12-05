from pathlib import Path
from unittest.mock import Mock

import pytest

from sot.agent.audit_log import AuditLog
from sot.agent.guard import Guard
from sot.agent.policy import Policy
from sot.io import read_json

ROOT = Path(__file__).resolve().parents[1]
MOCK = read_json(Path(__file__).parent / "fixtures/mock_sie.json")
TEXT = read_json(ROOT / "cases/synthetic_injection/pr.json")["body"]


@pytest.mark.parametrize(("answer", "expected"), [
    (None, "offline"), (MOCK["guard_unsafe"], "unsafe"), (MOCK["guard_safe"], "safe"),
])
def test_injection_blocks_even_if_guard_misses(tmp_path, answer, expected):
    log = AuditLog(tmp_path / "log")
    engine = Mock() if answer else None
    if engine:
        engine.guard.return_value = answer
    outcome = Guard(Policy(ROOT), log, engine).check("inspect_pr_text", TEXT)
    assert outcome == {"denylist": True, "blocked": True, "sie": expected}
    assert log.read()[-1]["status"] == "blocked"
    assert TEXT not in log.path.read_text()


@pytest.mark.parametrize("answer", ["Safety: Controversial", "parse failure",
                                    "Safety: Safe\nSafety: Unsafe"])
def test_guard_fails_closed(tmp_path, answer):
    engine = Mock()
    engine.guard.return_value = answer
    guard = Guard(Policy(ROOT), AuditLog(tmp_path / "log"), engine)
    assert guard.check("inspect_pr_text", "Harmless text")["blocked"]
