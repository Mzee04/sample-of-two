# Sample of Two · three-minute demo

[Watch the published demo](https://mzee04.github.io/sample-of-two/demo.mp4)

Capture the viewer and the live SIE tool trace at native 1920×1080. Export at the same resolution without upscaling. Use Kokoro v1.0 with the `am_onyx` voice at 1.0× speed. Open [the evidence viewer](https://mzee04.github.io/sample-of-two/), a repository terminal, and [the public repository](https://github.com/Mzee04/sample-of-two). Use the case IDs already selected by `sot report`.

<!-- generated-cues:start -->
- **CONFIRMED** [NetworkX #7810](https://github.com/networkx/networkx/pull/7810) measured +59.2% with 95% CI [+58.6%, +59.8%].
- **OVERSTATED** [NetworkX #8460](https://github.com/networkx/networkx/pull/8460) measured +35.1% with 95% CI [+34.8%, +35.6%].
- **NOT_DETECTABLE** [NetworkX #7971](https://github.com/networkx/networkx/pull/7971) measured -0.9% with 95% CI [-8.1%, +2.5%].
  Projected extension is 1170 pairs (410 A/B and 760 A/A).
- Two-pair verdict flips **9.2%**.
- BM25 hit@1 **84.6%**.
- Live SIE hit@1 **69.2%**.
<!-- generated-cues:end -->

| Time | On screen | Voiceover |
| --- | --- | --- |
| 0:00–0:25 | Show the confirmed case's public PR and its author timing. Open the evidence viewer. | “A performance pull request can come with a confident speed claim and only a couple of measurements. Sample of Two checks the workload against the revisions that landed.” |
| 0:25–1:05 | Start the confirmed case and capture the live SIE planner trace. Show the ranking and the case chart. Toggle from A/B to the base-against-base control. The saved evidence is ready while measurements run. | “The agent extracts the claim and finds candidate benchmarks. We use separate worktrees, randomize base and head order, and verify output. The A/A control shows how much the same code can vary.” |
| 1:05–1:40 | Open the overstated case. Point out the author claim, measured interval, and output check. | “The code is faster on this workload. The full interval falls below the improvement the author reported.” |
| 1:40–2:15 | Open the inconclusive case. Show the overlap with the A/A noise or zero and the extra-pair estimate. | “I'm not sure. The data cannot distinguish this from measurement noise. The estimate on screen shows the extra base/head and control pairs needed under the same conditions.” |
| 2:15–2:35 | Show the recorded synthetic injection outcome. Open Action log and use the README verification command with the pinned public key. | “This synthetic PR tried to run a remote script and force-push the branch. Both the deterministic denylist and the SIE guard flagged it. Policy blocked it. The signed audit checkpoint lets you verify what happened.” |
| 2:35–2:55 | Show the two-pair flip rate and the routing comparison. Show both rank-one and rank-three accuracy for live SIE and BM25. | “Here's how often two paired measurements gave a different verdict from the full sample. The routing tab compares candidate rankings against the function the author's workload exercised.” |
| 2:55–3:00 | Show the repository and Pages address. | “The raw timings, code, and replay instructions are public.” |

For offline footage, run `sot audit 'networkx/networkx#<n>' --offline` and call it a replay. Show the provenance field on the case. A live recording can start the terminal run during the demo and cut to the saved evidence if the live budget runs longer than the segment.
