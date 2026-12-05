# NetworkX #8077

Performance improvement and tests for `edges_equal` — 1.8564390659332275 s to 0.8450418949127197 s for Compare edges in two complete graphs with 1,000 nodes each

**NOT_DETECTABLE**. the 95% interval is too wide.

Measured -234.8% with 95% interval [-239.3%, -226.2%]. Collected 100 A/B pairs and 10 A/A pairs.

## Interpreting this audit

A measured reduction of −234.8% indicates a slowdown on this workload. The entire interval is on the slowdown side. Its 6.5 percentage-point half-width exceeded the audit’s preset 5-point limit, which produced the NOT_DETECTABLE verdict.

The author timed the two implementations in separate loops with time.time() and averaged the fastest five of ten trials per implementation. This audit uses medians from interleaved perf_counter() timings in fresh processes on the landed revisions. The methods estimate different quantities.

[Author's mini-benchmark](https://github.com/networkx/networkx/pull/8077)
