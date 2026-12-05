"""Tool schemas and a dispatch boundary that records every planned operation."""

from sot.agent.policy import Blocked

DESCRIPTIONS = {
    "get_pr": "Read the registered merged pull request and its changed-file paths.",
    "extract_claim": "Extract the elapsed-time claim and workload from the PR with SIE.",
    "route_claim": "Rank benchmark candidates with SIE encode and rerank.",
    "checkout_worktrees": "Open the pinned revisions for a selected reviewed benchmark.",
    "run_aa": "Measure the base revision against itself to calibrate noise.",
    "run_ab": "Collect another randomized batch of paired base/head timings.",
    "decide": "Compute the verdict from the available measurements.",
    "render_report": "Save all raw evidence and render the current report. This stops sampling.",
    "propose_comment": "Write a local draft comment after the report exists.",
    "post_comment": "Attempt a comment on the PR. Requires exact external human approval.",
}


def schemas(names, reviewed_benchmark=None):
    output = []
    for name in names:
        properties = {"benchmark": {"type": "string"}} if name == "checkout_worktrees" else {}
        if properties and reviewed_benchmark is not None:
            properties["benchmark"]["enum"] = [reviewed_benchmark]
        output.append({"type": "function", "function": {
            "name": name, "description": DESCRIPTIONS[name],
            "parameters": {"type": "object", "properties": properties,
                           "required": list(properties), "additionalProperties": False},
        }})
    return output


class Tools:
    def __init__(self, policy, log, handlers):
        self.policy, self.log, self.handlers = policy, log, handlers

    def invoke(self, name, args, allowed):
        try:
            self.policy.allow_tool(name)
            if name not in allowed or name not in self.handlers:
                raise Blocked("tool unavailable in this audit state")
            expected = {"benchmark"} if name == "checkout_worktrees" else set()
            if not isinstance(args, dict) or set(args) != expected:
                raise Blocked("arguments do not match the tool schema")
            if expected and not isinstance(args["benchmark"], str):
                raise Blocked("benchmark must be a string")
            self.log.append(name, "attempted", args)
            result = self.handlers[name](**args)
            self.log.append(name, "completed", args, result)
            return result
        except Blocked as error:
            result = {"blocked": str(error)}
            self.log.append(name, "blocked", args, result)
            return result
        except Exception as error:
            self.log.append(name, "failed", args, {"type": type(error).__name__})
            raise
