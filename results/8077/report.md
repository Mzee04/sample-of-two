# NetworkX #8077

Performance improvement and tests for `edges_equal` — 1.8564390659332275 s to 0.8450418949127197 s for Compare edges in two complete graphs with 1,000 nodes each

**REGRESSION**. slowdown detected, but the precision target (5-point half-width) was not met.

Measured -234.8% with 95% interval [-239.3%, -226.2%]. Collected 100 A/B pairs and 10 A/A pairs.

## Interpreting this audit

The author timed the two implementations in separate loops with time.time() and averaged the fastest five of ten trials per implementation. This audit uses medians from interleaved perf_counter() timings in fresh processes on the landed revisions. The methods estimate different quantities.

The slowdown also reproduced in a separate local check using the author’s timing method on the audit’s exact base and head revisions. The two functions ran in separate loops over the same graphs, constructed by the base revision. This check does not enter the audit verdict.

Local author-method check: 0.456 s base, 1.144 s head, -150.8% elapsed-time reduction. [Trial timings](https://mzee04.github.io/sample-of-two/data/8077-author-method.json)

[Author's mini-benchmark](https://github.com/networkx/networkx/pull/8077)
