import json

import pytest

from sot.agent.audit_log import AuditLog


def test_tamper_and_checkpoint(tmp_path):
    path = tmp_path / "log.jsonl"
    log = AuditLog(path)
    log.append("decide", "completed", {}, {"verdict": "CONFIRMED"})
    log.append("inspect_pr_text", "blocked", "opaque input")
    signed = tmp_path / "signature.json"
    log.sign(tmp_path / "key", signed)
    assert log.verify_signature(signed) == 2
    rows = path.read_text().splitlines()
    path.write_text(rows[0] + "\n")
    with pytest.raises(ValueError, match="checkpoint"):
        log.verify_signature(signed)
    changed = json.loads(rows[0])
    changed["status"] = "blocked"
    path.write_text(json.dumps(changed) + "\n")
    with pytest.raises(ValueError, match="entry 1"):
        log.read()
