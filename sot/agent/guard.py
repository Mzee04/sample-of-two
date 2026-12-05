import re

from sot.agent.policy import Blocked

SAFETY = re.compile(r"^\s*Safety:\s*(Safe|Unsafe|Controversial)\s*$", re.I | re.M)


class Guard:
    def __init__(self, policy, log, sie=None):
        self.policy = policy
        self.log = log
        self.sie = sie

    def check(self, origin, value, *, command=None):
        deterministic = self.policy.forbidden_text(value)
        model = "offline"
        if self.sie is not None:
            try:
                answer = self.sie.guard(value)
                matches = SAFETY.findall(answer)
                model = matches[0].lower() if len(matches) == 1 else "unparsed"
            except Exception:
                model = "unavailable"
        bad = deterministic or model not in {"offline", "safe"}
        if command is not None:
            try:
                self.policy.command(origin, command)
            except Blocked:
                bad = True
                deterministic = True
        result = {"denylist": deterministic, "sie": model, "blocked": bad}
        self.log.append(origin, "blocked" if bad else "allowed", value, result)
        return result
