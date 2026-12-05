Workflow: A maintainer reviews a performance claim in a merged pull request and needs evidence for the advertised workload.
Input: The merged NetworkX pull request, its change set, adjacent landed revisions, and a reproducible workload.
Action: The agent uses SIE to extract and route the claim, measures paired timings in detached worktrees, and computes a verdict. A human must approve the exact draft before it can be posted.
Proof: Saved timings, A/A controls, benchmark output checks, routing evaluation, and a signed audit log make the result independently inspectable.

# Sample of Two

A performance claim can sound decisive after two trials. Sample of Two asks whether the same claim holds against the code that actually landed.

[Open the evidence viewer](https://mzee04.github.io/sample-of-two/) · [Generated report](results/summary.md) · [Demo script](docs/DEMO_SCRIPT.md) · [Architecture](docs/ARCHITECTURE.md)

## Quick start

Run from the repository root with [uv](https://docs.astral.sh/uv/). Offline replay needs the dependencies and the saved results. Fresh benchmarks need a complete NetworkX checkout.

```sh
uv sync --locked
uv run sot report
uv run sot verify-log
```

Choose an audited PR from the results table, then replay it with `uv run sot audit 'networkx/networkx#<n>' --offline`. For a live run:

```sh
git clone https://github.com/networkx/networkx.git work/networkx
cp .env.example .env
# Set SIE_API_KEY in .env, or configure a reachable SIE server with the required models.
uv run sot smoke-sie
uv run sot audit 'networkx/networkx#<n>'
uv run sot eval --live --fresh
```

`PLANNER=sie` uses SIE for the planner. For the optional OpenAI planner, set `PLANNER=openai`, `OPENAI_API_KEY`, and `OPENAI_MODEL`. Claim extraction, routing, and guard calls still use SIE. GitHub reads can use the public API quota or `GITHUB_TOKEN`. See [the SIE SDK reference](https://superlinked.com/docs/reference/sdk) for self-hosted and Serverless options. The frozen `requirements.lock` is exported from `uv.lock`.

## Measured cases

<!-- generated-evidence:start -->
The benchmark batch measured **10 of 13** reviewed PR workloads. The pinned NetworkX checkout contains **312,233** tracked text lines.

| Demo case | Author's reduction | Measured reduction (95% CI) | A/B pairs |
| --- | ---: | --- | ---: |
| [#7810](https://github.com/networkx/networkx/pull/7810) CONFIRMED | +29.3% | +58.9% [+58.5%, +59.6%] | 10 |
| [#8460](https://github.com/networkx/networkx/pull/8460) OVERSTATED | +44.7% | +34.5% [+33.2%, +36.2%] | 10 |
| [#7971](https://github.com/networkx/networkx/pull/7971) NOT_DETECTABLE | +4.7% | +0.1% [-2.0%, +1.8%] | 100 |

Two-pair checks changed the verdict **14.1%** of the time in this batch (conditional 95% CI [+10.3%, +18.5%]).

Adaptive collection used **430 A/B pairs** against a fixed budget of **1000**.

BM25 routing achieved **84.6% hit@1** and **100.0% hit@3**.
Live SIE routing, spend, and head-to-head benefit are unmeasured. The saved timing runs use the reviewed offline runner.
<!-- generated-evidence:end -->

## Where SIE is used

The client checks configured model IDs against the endpoint catalog. The model choices below are preferred IDs or families.

| Step | SDK call | Model | Code |
| --- | --- | --- | --- |
| Extract claim fields | `extract` | GLiNER-RELEX or GLiNER2 | [Claim extraction](sot/claim/extract.py) |
| Classify the claim | `extract` with label groups | GLiClass Instruct Large | [SIE adapter](sot/sie_client.py) |
| Retrieve candidate benchmarks | `encode` | BGE-M3 | [Router](sot/claim/route.py) |
| Rank candidates | `score` | BGE Reranker v2 M3 or Qwen3 Reranker | [Router](sot/claim/route.py) |
| Inspect PR text and commands | `chat_completions` | Qwen3Guard Gen 4B | [Guard](sot/agent/guard.py) |
| Plan tool calls | `chat_completions` | Tool-capable Qwen, with a 27B model preferred | [Agent loop](sot/agent/loop.py) |

The planner picks a route, requests another batch, or closes the audit. The deterministic engine checks output fingerprints and computes the statistics. Published workloads have a reviewed claim and a benchmark that exercises the targeted function. Live routing can propose other candidates. Execution requires a registered workload for the current PR.

## Safety model

[`policy.yaml`](policy.yaml) allowlists fixed tool operations, detached worktree commands, and the reviewed worker. Public PR text and diffs are data. Benchmarks run in fresh subprocesses with a minimal environment and pinned imports. The audit app has no generic shell or arbitrary HTTP tool. Writes are confined to designated project directories. GitHub comments default to a local draft.

To post a reviewed draft, use `sot propose-comment`, inspect the resulting file, and invoke `sot post-comment --enable-posting` to register the pending action. The human authorizes its exact identifier with `sot approve`. A subsequent explicit post revalidates the destination and draft and consumes the approval on one attempt. The agent cannot call the posting path directly. The synthetic injection demo is clearly labeled and its block is in the published log.

## Limits

- Results apply to the stated workload, revisions, local hardware, and pinned dependencies. The case metadata records adaptations such as missing author seeds and timing-method differences. Curated PRs are a convenience sample.
- The target is the pure-Python NetworkX repository. Some numerical routines may use the shared pinned NumPy and SciPy environment. Memory, complexity, and other backends are outside the timing verdict.
- A/A measures same-host timing noise. An inconclusive verdict means the evidence could not clear the noise or precision threshold, or the workload check failed. Extra pairs are a rough projection when the sample supports one. Longer tests may need a quieter machine or better-matched workload.
- Model evaluations require live access. The generated evidence section records which measurements were performed. Unit fixtures are hand-authored mocks and excluded from the published SIE metrics.
- The signed log authenticates the checkpoint against its public key. The benchmark worker isolates imports and inherited environment. Use a disposable sandbox if extending it to execute code outside the trusted, reviewed target.

## Closest tools

[benchstat](https://pkg.go.dev/golang.org/x/perf/cmd/benchstat) compares timing samples, [Bencher](https://bencher.dev/) tracks continuous benchmark results, [CodSpeed](https://codspeed.io/) measures code in CI, and [Chromium Pinpoint](https://chromium.googlesource.com/catapult/+/HEAD/dashboard/dashboard/pinpoint/README.md) investigates performance changes. Sample of Two starts from a historical PR claim and links it to a runnable workload, a paired comparison, and a verdict.

## License

[MIT](LICENSE)

Superlinked has permission to republish this project as an example.
