# Sample of Two · evidence

13 of 13 mined PR workloads measured.
Live SIE audits completed 13. Reviewed workload fallbacks after an SIE miss 1.

| PR | Benchmark | Claimed | Measured (95% CI) | Verdict | A/B pairs |
| --- | --- | ---: | --- | --- | ---: |
| [#7810](https://github.com/networkx/networkx/pull/7810) | `square_clustering` | +29.3% | +59.2% [+58.6%, +59.8%] | CONFIRMED | 10 |
| [#7946](https://github.com/networkx/networkx/pull/7946) | `center` | +99.9% | +99.9% [+99.9%, +99.9%] | CONFIRMED | 10 |
| [#7971](https://github.com/networkx/networkx/pull/7971) | `connected_components` | +4.7% | -0.9% [-8.1%, +2.5%] | NOT_DETECTABLE | 10 |
| [#8023](https://github.com/networkx/networkx/pull/8023) | `single_source_dijkstra` | +96.4% | +98.3% [+98.2%, +98.3%] | CONFIRMED | 10 |
| [#8077](https://github.com/networkx/networkx/pull/8077) | `edges_equal` | +54.5% | -234.8% [-239.3%, -226.2%] | REGRESSION | 100 |
| [#8158](https://github.com/networkx/networkx/pull/8158) | `harmonic_centrality` | +10.2% | +8.1% [+7.4%, +9.2%] | NOT_DETECTABLE | 10 |
| [#8206](https://github.com/networkx/networkx/pull/8206) | `shortest_path` | +12.6% | +13.5% [+12.6%, +14.9%] | CONFIRMED | 10 |
| [#8218](https://github.com/networkx/networkx/pull/8218) | `single_source_dijkstra_path` | +3.5% | -0.4% [-3.0%, +1.7%] | NOT_DETECTABLE | 10 |
| [#8266](https://github.com/networkx/networkx/pull/8266) | `is_connected` | +11.4% | +12.2% [+10.5%, +13.4%] | CONFIRMED | 10 |
| [#8460](https://github.com/networkx/networkx/pull/8460) | `all_shortest_paths` | +44.7% | +35.1% [+34.8%, +35.6%] | OVERSTATED | 10 |
| [#8756](https://github.com/networkx/networkx/pull/8756) | `gomory_hu_tree` | +26.5% | +37.8% [+37.4%, +38.2%] | CONFIRMED | 10 |
| [#8844](https://github.com/networkx/networkx/pull/8844) | `all_shortest_paths` | +11.1% | +8.0% [+6.7%, +8.9%] | MAGNITUDE_UNRESOLVED | 10 |
| [#9002](https://github.com/networkx/networkx/pull/9002) | `bridges` | +72.2% | +65.1% [+64.5%, +66.4%] | OVERSTATED | 10 |

## Sample of Two

The two-pair point verdict disagreed with the full verdict in 9.2% of the mini-experiments (equal weight per case, conditional bootstrap 95% CI [+4.8%, +13.7%]).
Adaptive A/B pairs used 220 of 1300 in the fixed budget.

## Routing, extraction, and spend

- BM25 strict Hit@1 84.6%, Hit@3 100.0%.
- SIE strict Hit@1 69.2%, Hit@3 100.0%.
- Evaluation credits debited 408.000000.

SIE magnitude extraction was missing in 4/13 cases and within 5 percentage points of the reviewed value in 6/13. Across 9 extracted values, the mean absolute error was 18.2 percentage points and the median was 4.5 points. Magnitude extraction is a diagnostic only. Verdicts use human-reviewed claim values. The extractor takes the first parseable magnitude from the PR text truncated to 1,800 characters.
