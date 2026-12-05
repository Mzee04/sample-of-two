"""Git worktrees, sanitized worker subprocesses, and interleaved samples."""

import json
import os
import platform
import random
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from functools import partial
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from sot.agent.policy import SHA, Blocked
from sot.bench.stats import BATCH, analyze

WARMUP_PAIRS = 1
MAX_LOAD_PER_CPU = 1.25


class BenchmarkError(RuntimeError):
    pass


class Runner:
    def __init__(self, root, policy, guard, repo=None):
        self.root = Path(root).resolve()
        self.policy, self.guard = policy, guard
        self.repo = policy.within("work", repo or self.root / "work" / "networkx")
        self.scratch = policy.within("work", self.root / "work" / "runs")
        self.scratch.mkdir(parents=True, exist_ok=True)
        self.cpu = min(os.sched_getaffinity(0)) + 1 if hasattr(os, "sched_getaffinity") else 0

    def _exec(self, action, argv, *, timeout=60, cwd=None, env=None, cleanup=False):
        self.policy.command(action, argv)
        assessment = self.guard.check(action, " ".join(argv), command=argv)
        if assessment["blocked"] and not cleanup:
            raise Blocked(f"{action} rejected by command guard")
        # Policy-approved cleanup is confined to a worktree just created by this runner.
        try:
            return subprocess.run(argv, check=True, capture_output=True, text=True,
                                  timeout=timeout, cwd=cwd, env=env).stdout
        except subprocess.TimeoutExpired:
            raise
        except subprocess.CalledProcessError as error:
            detail = (error.stderr or "").splitlines()[-1:]
            raise BenchmarkError(f"{action} process failed ({error.returncode}) {detail}") from None

    @staticmethod
    def _env():
        return {
            "PATH": os.defpath,
            "LANG": "C.UTF-8",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "PYTHONHASHSEED": "0",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONNOUSERSITE": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "OMP_NUM_THREADS": "1",
            "VECLIB_MAXIMUM_THREADS": "1",
        }

    @contextmanager
    def checkout(self, base, head):
        if not all(SHA.fullmatch(ref) for ref in (base, head)):
            raise Blocked("revision must be a complete SHA")
        environment = self._env()
        environment["GIT_CONFIG_COUNT"] = "2"
        environment["GIT_CONFIG_KEY_0"] = "core.hooksPath"
        environment["GIT_CONFIG_VALUE_0"] = os.devnull
        environment["GIT_CONFIG_KEY_1"] = "protocol.allow"
        environment["GIT_CONFIG_VALUE_1"] = "never"
        with TemporaryDirectory(dir=self.scratch) as temporary, ExitStack() as cleanup:
            paths = [Path(temporary) / arm for arm in ("base", "head")]
            for path, revision in zip(paths, (base, head), strict=True):
                git = partial(self._exec, "checkout_worktrees", cwd=self.repo, env=environment)
                git(["git", "worktree", "add", "--detach", str(path), revision])
                cleanup.callback(git, ["git", "worktree", "remove", str(path)], cleanup=True)
            yield paths

    def _pair(self, action, paths, pr, workload, rng, deadline):
        order = [0, 1]
        rng.shuffle(order)
        results = [None, None]
        for arm in order:
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(action, 0)
            checkout = paths[arm]
            env = self._env() | {
                "PYTHONPATH": os.pathsep.join((str(checkout), str(self.root))),
                "SOT_CHECKOUT": str(checkout),
            }
            argv = [sys.executable, "-m", "sot.bench.worker", str(pr), workload, str(self.cpu)]
            results[arm] = json.loads(self._exec(
                action, argv, cwd=checkout, env=env, timeout=min(remaining, 60))
            )
        return {"order": order, "seconds": [item["seconds"] for item in results],
                "proofs": [item["proof"] for item in results],
                "load_per_cpu": os.getloadavg()[0] / (os.cpu_count() or 1)}

    def session(self, paths, pr, workload, max_pairs, seconds, seed=17):
        return RunSession(self, paths, pr, workload, max_pairs, seconds, seed)


class RunSession:
    def __init__(self, runner, paths, pr, workload, max_pairs, seconds, seed):
        if not BATCH <= max_pairs <= 100 or max_pairs % BATCH or seconds <= 0:
            raise ValueError("max pairs must be a multiple of ten from 10 to 100")
        self.runner, self.paths, self.pr, self.workload = runner, paths, pr, workload
        self.max_pairs, self.seed = max_pairs, seed
        self.deadline = monotonic() + seconds
        self.rng = random.Random(seed)
        self.aa, self.ab = [], []
        self.warmups = {}
        self.reason = None
        self.host = {
            "python": platform.python_version(), "os": platform.platform(),
            "cpu": platform.machine(), "logical_cpus": os.cpu_count(),
            "pinned_cpu": runner.cpu - 1 if runner.cpu else None,
            "numpy": version("numpy"), "scipy": version("scipy"),
            "max_load_per_cpu": MAX_LOAD_PER_CPU,
        }

    def _collect(self, action, paths, results, count):
        if self.reason:
            return
        try:
            for _ in range(WARMUP_PAIRS if action not in self.warmups else 0):
                self.warmups[action] = self.runner._pair(
                    action, paths, self.pr, self.workload, self.rng, self.deadline)
            for _ in range(count):
                load = os.getloadavg()[0] / (os.cpu_count() or 1)
                if load > MAX_LOAD_PER_CPU:
                    self.reason = "noisy_host"
                    return
                sample = self.runner._pair(
                    action, paths, self.pr, self.workload, self.rng, self.deadline)
                results.append(sample)
                if sample["load_per_cpu"] > MAX_LOAD_PER_CPU:
                    self.reason = "noisy_host"
                    return
        except subprocess.TimeoutExpired:
            self.reason = "wall_budget"

    def run_aa(self):
        if not self.aa:
            self._collect("run_aa", [self.paths[0]] * 2, self.aa, BATCH)
        return len(self.aa)

    def run_ab(self):
        self._collect("run_ab", self.paths, self.ab, min(BATCH, self.max_pairs - len(self.ab)))
        return len(self.ab)

    def raw(self):
        return {"ab": self.ab, "aa": self.aa, "warmups": self.warmups, "host": self.host,
                "max_pairs": self.max_pairs, "seed": self.seed, "stop_reason": self.reason}


def decide_raw(raw, claimed):
    ab, aa = raw["ab"], raw["aa"]
    if len(ab) < 2 or len(aa) < 2:
        raise BenchmarkError("insufficient complete pairs for a timing interval")
    proof = {value for pair in [*ab, *aa, *raw["warmups"].values()] for value in pair["proofs"]}
    assessment = analyze(
        [pair["seconds"] for pair in ab], [pair["seconds"] for pair in aa], claimed,
        max_pairs=raw["max_pairs"], seed=raw["seed"], noisy=raw["stop_reason"] == "noisy_host",
    )
    assessment["matching_workload_output"] = len(proof) == 1
    if len(proof) != 1:
        assessment.update(verdict="NOT_DETECTABLE", reason="functional output differed",
                          extra_pairs=None, extra_ab_pairs=None, extra_aa_pairs=None)
    return assessment
