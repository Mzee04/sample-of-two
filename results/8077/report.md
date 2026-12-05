# NetworkX #8077

Performance improvement and tests for `edges_equal` — 1.8564390659332275 s to 0.8450418949127197 s for Compare edges in two complete graphs with 1,000 nodes each

**REGRESSION**. slowdown detected, but the precision target (5-point half-width) was not met.

Measured -234.8% with 95% interval [-239.3%, -226.2%]. Collected 100 A/B pairs and 10 A/A pairs.

## Interpreting this audit

The author timed the two implementations in separate loops with time.time() and averaged the fastest five of ten trials per implementation. This audit uses medians from interleaved perf_counter() timings in fresh processes on the landed revisions. The methods estimate different quantities.

[Author's mini-benchmark](https://github.com/networkx/networkx/pull/8077)
