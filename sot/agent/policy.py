"""Allow fixed tool operations and a single-use approval for an exact comment."""

import re
from pathlib import Path

import yaml

from sot.io import digest

SHA = re.compile(r"[0-9a-f]{40}")
PR = re.compile(r"networkx/networkx#([1-9][0-9]*)")
SAFE_NAME = re.compile(r"[a-z][a-z0-9_]*")
REVIEWED_KEYS = {"post_comment"}


class Blocked(RuntimeError):
    pass


class Policy:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.config = yaml.safe_load((self.root / "policy.yaml").read_text())
        self.forbidden = [re.compile(pattern) for pattern in self.config["forbidden_patterns"]]

    def allow_tool(self, name):
        if name not in self.config["allowed_tools"]:
            raise Blocked("tool outside allowlist")

    def forbidden_text(self, text):
        return any(pattern.search(text) for pattern in self.forbidden)

    def within(self, category, path):
        parent = (self.root / self.config["paths"][category]).resolve()
        target = Path(path).resolve()
        if parent.parent != self.root or not target.is_relative_to(parent) or target == parent:
            raise Blocked(f"path outside {category}")
        return target

    def command(self, action, argv):
        self.allow_tool(action)
        if self.forbidden_text(" ".join(argv)):
            raise Blocked("command matches denylist")
        if action == "checkout_worktrees" and argv[:2] == ["git", "worktree"]:
            if len(argv) == 6 and argv[2:4] == ["add", "--detach"] and SHA.fullmatch(argv[5]):
                self.within("work", argv[4])
                return
            if len(argv) == 4 and argv[2] == "remove":
                self.within("work", argv[3])
                return
        if (
            action in {"run_ab", "run_aa"}
            and len(argv) == 6
            and Path(argv[0]).is_absolute()
            and re.fullmatch(r"python(?:3(?:\.12)?)?", Path(argv[0]).name)
            and argv[1:3] == ["-m", "sot.bench.worker"]
            and argv[3].isdigit()
            and SAFE_NAME.fullmatch(argv[4])
            and re.fullmatch(r"[0-9]+", argv[5])
        ):
            return
        raise Blocked("command outside allowlist")

    def validate_comment(self, pr, body):
        self.allow_tool("post_comment")
        if not PR.fullmatch(pr) or not isinstance(body, str) or not 1 <= len(body) <= 6000:
            raise Blocked("invalid comment destination or draft")
        if self.forbidden_text(body):
            raise Blocked("unsafe comment draft")

    def needs_approval(self, name):
        return name in REVIEWED_KEYS or name in self.config["approval_required"]


def approval_state(records, action_id):
    return [record["status"] for record in records if record.get("action_id") == action_id]


def approve(log, action_id):
    if not re.fullmatch(r"[0-9a-f]{64}", action_id):
        raise Blocked("invalid approval id")

    def pending(records):
        states = approval_state(records, action_id)
        if "pending" not in states or {"approved", "consumed"}.intersection(states):
            raise Blocked("action is not pending")

    log.append("post_comment", "approved", action_id=action_id, require=pending)


def begin_post(policy, log, pr, body, *, enabled):
    data = {"pr": pr, "body": body}
    action_id = digest({"tool": "post_comment", **data})
    try:
        policy.validate_comment(pr, body)
        if not enabled:
            raise Blocked("posting disabled")
        if policy.needs_approval("post_comment"):
            def approval(records):
                states = approval_state(records, action_id)
                if "approved" not in states or "consumed" in states:
                    raise Blocked("missing unused approval")

            try:
                log.append("post_comment", "consumed", data, action_id=action_id, require=approval)
            except Blocked:
                log.append("post_comment", "pending", data, action_id=action_id)
                raise
    except Blocked as error:
        log.append("post_comment", "blocked", data, str(error), action_id=action_id)
        raise Blocked(f"{error}; action ID {action_id}") from None
    return action_id
