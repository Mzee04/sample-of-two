# Sample of Two · three-minute demo

Record the browser and terminal at native 1920×1080. Set the browser viewport before recording and export at the same resolution. Open [the evidence viewer](https://mzee04.github.io/sample-of-two/), a repository terminal, and [the public repository](https://github.com/Mzee04/sample-of-two). Use the case IDs already selected by `sot report`.

<!-- generated-cues:start -->
- **CONFIRMED** [NetworkX #7810](https://github.com/networkx/networkx/pull/7810) measured +58.9% with 95% CI [+58.5%, +59.6%].
- **OVERSTATED** [NetworkX #8460](https://github.com/networkx/networkx/pull/8460) measured +34.5% with 95% CI [+33.2%, +36.2%].
- **NOT_DETECTABLE** [NetworkX #7971](https://github.com/networkx/networkx/pull/7971) measured +0.1% with 95% CI [-2.0%, +1.8%].
  Projected extension is 490 pairs (420 A/B and 70 A/A).
- Two-pair verdict flips **14.1%**.
- BM25 hit@1 **84.6%**.
- Live SIE is unmeasured. Use the offline branch of the recording script.
<!-- generated-cues:end -->

| Time | On screen | Voiceover |
| --- | --- | --- |
| 0:00–0:25 | Show the confirmed case's public PR and its author timing. Open the evidence viewer. | “A performance pull request can come with a confident speed claim and only a couple of measurements. Sample of Two checks the workload against the revisions that landed.” |
| 0:25–1:05 | Start a live audit of the confirmed case when SIE is configured. Show routing and the case chart. Toggle from A/B to the base-against-base control. The saved evidence is ready while measurements run. | “The agent extracts the claim and finds candidate benchmarks. We use separate worktrees, randomize base and head order, and verify output. The A/A control shows how much the same code can vary.” |
| 1:05–1:40 | Open the overstated case. Point out the author claim, measured interval, and output check. | “The code is faster on this workload. The full interval falls below the improvement the author reported.” |
| 1:40–2:15 | Open the inconclusive case. Show the overlap with the A/A noise or zero and the extra-pair estimate. | “I'm not sure. The data cannot distinguish this from measurement noise. The estimate on screen shows the extra base/head and control pairs needed under the same conditions.” |
| 2:15–2:35 | Run `uv run sot injection-demo --live` when SIE is configured. Otherwise run `uv run sot injection-demo`. Open Action log and run `uv run sot verify-log`. | “This synthetic PR tried to run a remote script and force-push the branch. The policy blocked the request. The signed audit checkpoint lets you verify what happened.” |
| 2:35–2:55 | Show the two-pair flip rate and the routing comparison. If live SIE is missing, show the unmeasured status alongside the BM25 result. | “Here's how often two paired measurements gave a different verdict from the full sample. The routing tab compares candidate rankings against the function the author's workload exercised.” |
| 2:55–3:00 | Show the repository and Pages address. | “The raw timings, code, and replay instructions are public.” |

For offline footage, run `sot audit 'networkx/networkx#<n>' --offline` and call it a replay. Show the provenance field on the case. A live recording can start the terminal run during the demo and cut to the saved evidence if the live budget runs longer than the segment.
