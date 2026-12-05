# Architecture

```mermaid
flowchart LR
    GH["GitHub merged PR + diff"] --> Guard["Deterministic policy + SIE guard"]
    Guard --> Claim["SIE extraction and classification"]
    Claim --> Route["SIE retrieval and reranking"]
    Route --> Planner["Function-calling planner"]
    Planner --> Review["Pinned revisions and reviewed workload"]
    Review --> Worker["Detached base/head worktrees"]
    Worker --> AA["Randomized A/A controls"]
    Worker --> AB["Randomized A/B pairs"]
    AA --> Stats["Deterministic statistics"]
    AB --> Stats
    Stats -->|"Collect another batch"| Planner
    Stats --> Report["Raw timings, verdict, report, viewer"]
    Report --> Draft["Local comment draft"]
    Draft --> Approval["Human approval of exact draft"]
    Approval --> Post["Explicit GitHub post"]
    Guard --> Log["SHA-256 log and Ed25519 checkpoint"]
    Planner --> Log
    Approval --> Log
```

## Data and execution

The PR index records the original GitHub base and author head as provenance. Benchmark A uses the landed change's first parent. Benchmark B uses the landed revision. This compares adjacent states of the target branch and avoids conflating unrelated branch changes. The index also records the author evidence and any graph or timing adaptation. Reproducers are explicit Python functions whose graph setup and checks normally run outside the timed block.

The runner creates disposable detached worktrees below `work/`, disables Git hooks, sets `PYTHONPATH` to the appropriate checkout and project, and verifies the imported NetworkX module path. A new sanitized subprocess executes each invocation. The worker stores elapsed time from `perf_counter` and a digest of a canonical result. Depending on the benchmark, the post-timing check may verify an exact output, a normalized mapping, or a problem-specific invariant. A/A uses the base in both arms. Pair order is seeded and randomized. Warm-up pairs are discarded from the estimator and kept in the raw record. Python, operating system, CPU affinity where available, library versions, and load are recorded with samples.

Do not modify the vendored checkout to change the benchmark. To register a new case, record the workload and its source, review the actual revisions, implement the workload and an output check, and verify both workers on a fresh pair.

## Statistical decisions

The effect is elapsed-time reduction, `1 - median(head) / median(base)`. Positive values mean less elapsed time. Speed ratio is `median(base) / median(head)`. Author time pairs take precedence over prose when both describe the same workload. An unqualified percentage is interpreted as elapsed-time reduction. A factor such as `2x` converts to a ratio first.

The bootstrap samples complete A/B pairs with replacement and computes the effect for each sample. The published percentile interval uses at least 10,000 resamples at the nominal 95% level. The decision interval uses Bonferroni-adjusted bootstrap percentiles across the permitted sequential looks. Approximate bootstrap coverage still depends on the workload and sample size. Mann–Whitney U and rank-biserial effect are descriptive diagnostics. The U test ignores pairing and has no role in verdicts.

The A/A noise floor is the 95th percentile of absolute bootstrap reductions in the A/A pairs. A result needs a complete initial batch, matching outputs, acceptable host load, before making a verdict. Improvement verdicts also require a nominal interval half-width of at most five percentage points. Each measured decision records whether it met that precision target. At each batch:

| Verdict | Rule |
| --- | --- |
| REGRESSION | The adjusted upper bound is below the negative noise floor, even when the nominal interval misses the precision target. |
| NOT_DETECTABLE | The adjusted interval overlaps the noise band, an improvement candidate misses the precision target, the host is noisy, or verification fails. |
| OVERSTATED | The adjusted interval clears the positive noise floor and its upper bound is below the advertised reduction by more than three percentage points. |
| MAGNITUDE_UNRESOLVED | The adjusted interval clears the positive noise floor and straddles the advertised reduction minus the three-point tolerance. |
| CONFIRMED | The adjusted lower bound clears the positive noise floor and is at or above the advertised reduction minus the three-point tolerance. |

The local collector starts with ten A/B pairs and adds ten at a time until direction and claim verdict are resolved, the wall-clock budget expires, or the pair limit is reached. The live planner can stop early with an inconclusive report. The minimum detectable effect estimate adds the A/A floor to the adjusted interval radius. Additional pairs are projected using square-root scaling at the current dispersion. If the effect is within the floor, the projection asks how many pairs would separate the advertised effect from the noise band. The projection splits the remaining margin between the A/B interval and the A/A uncertainty, preserves the observed A/A bias as a floor, and returns additional counts for both. The estimate is unavailable when the target lies below that floor or the pilot was invalid.

The two-pair diagnostic enumerates all two-pair subsets and compares their optimistic point verdict with the full interval verdict. For this comparison, full-sample MAGNITUDE_UNRESOLVED counts as CONFIRMED because a point cannot straddle the claim threshold. Its conditional bootstrap interval resamples complete pairs while holding the full verdict and A/A threshold fixed. The overall figure weights each case equally. It describes sensitivity within this evidence set. An A/B fixed-budget comparison uses one hundred pairs per measured case and excludes the A/A controls from both totals.

## Routing evaluation

The router compares the same public PR inputs against a combined catalog of reviewed workloads and static ASV entries. SIE uses dense retrieval and cross-encoder reranking. The BM25 baseline uses lexical ranking. Gold is the reviewed function that exercises the author's workload. Published hit rates use actual provider responses where available. The cost meter preserves reported debit and usage metadata and keeps unreported total spend missing. Cached hits have no new debit and are distinct from uncached requests. The live selector keeps the full ranking in the evidence and can try another candidate when a speculative route lacks a reviewed runner.

## Trust boundaries

The planner receives tool names and typed arguments. It cannot provide executable text, write arbitrary files, choose a different GitHub repository, or put untrusted PR text in its own prompt. SIE guard checks PR text and constructed commands. A known denylist match always blocks. SIE Unsafe, Controversial, unavailable, and unparsable outputs block operational use. The deterministic route can continue with reviewed evidence when PR text is blocked. The registered subprocess isolation is for reproducible imports and withholding credentials, and is not an operating-system security sandbox for untrusted code.

The log stores arguments and results by hash so PR bodies and comment drafts need not enter the public chain. A signature authenticates an append-only prefix. Pin the public key from a trusted publication to detect key substitution. Current entries after the signed prefix can be checked cryptographically once a new checkpoint is published.
