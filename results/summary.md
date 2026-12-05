# Sample of Two · evidence

13 of 13 mined PR workloads measured.

| PR | Benchmark | Claimed | Measured (95% CI) | Verdict | A/B pairs |
| --- | --- | ---: | --- | --- | ---: |
| [#7810](https://github.com/networkx/networkx/pull/7810) | `square_clustering` | +29.3% | +58.9% [+58.5%, +59.6%] | CONFIRMED | 10 |
| [#7946](https://github.com/networkx/networkx/pull/7946) | `center` | +99.9% | +99.9% [+99.9%, +99.9%] | CONFIRMED | 10 |
| [#7971](https://github.com/networkx/networkx/pull/7971) | `connected_components` | +4.7% | +0.1% [-2.0%, +1.8%] | NOT_DETECTABLE | 100 |
| [#8023](https://github.com/networkx/networkx/pull/8023) | `single_source_dijkstra` | +96.4% | +98.2% [+98.2%, +98.3%] | CONFIRMED | 10 |
| [#8077](https://github.com/networkx/networkx/pull/8077) | `edges_equal` | +54.5% | -190.0% [-193.4%, -187.2%] | REGRESSION | 10 |
| [#8158](https://github.com/networkx/networkx/pull/8158) | `harmonic_centrality` | +10.2% | +7.2% [+6.6%, +8.0%] | CONFIRMED | 10 |
| [#8206](https://github.com/networkx/networkx/pull/8206) | `shortest_path` | +12.6% | +15.0% [+13.6%, +15.6%] | NOT_DETECTABLE | 100 |
| [#8218](https://github.com/networkx/networkx/pull/8218) | `single_source_dijkstra_path` | +3.5% | +0.2% [-1.1%, +1.4%] | NOT_DETECTABLE | 100 |
| [#8266](https://github.com/networkx/networkx/pull/8266) | `is_connected` | +11.4% | +13.1% [+10.7%, +16.6%] | CONFIRMED | 70 |
| [#8460](https://github.com/networkx/networkx/pull/8460) | `all_shortest_paths` | +44.7% | +34.5% [+33.2%, +36.2%] | OVERSTATED | 10 |
| [#8756](https://github.com/networkx/networkx/pull/8756) | `gomory_hu_tree` | +26.5% | +37.5% [+36.6%, +39.5%] | CONFIRMED | 10 |
| [#8844](https://github.com/networkx/networkx/pull/8844) | `all_shortest_paths` | +11.1% | +6.8% [+6.1%, +7.6%] | NOT_DETECTABLE | 100 |
| [#9002](https://github.com/networkx/networkx/pull/9002) | `bridges` | +72.2% | +64.2% [+63.3%, +65.5%] | OVERSTATED | 10 |

## Sample of Two

The two-pair point verdict disagreed with the full verdict in 12.7% of the mini-experiments (equal weight per case, conditional bootstrap 95% CI [+9.8%, +16.4%]).
Adaptive A/B pairs used 550 of 1300 in the fixed budget.

## Routing, extraction, and spend

- BM25 hit@1 84.6%, hit@3 100.0%.
- SIE evaluation pending.
- Live SIE spend and latency are unmeasured.
