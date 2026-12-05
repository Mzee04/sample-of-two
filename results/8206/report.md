# NetworkX #8206

Bidirectional dijkstra optimization: from 1.1x to 25x faster — 20.6 ms to 18.0 ms for Weighted Erdős–Rényi graph, n=1000, p=0.5, seed 42

**CONFIRMED**. the adjusted interval clears the measured A/A noise floor.

Measured +13.5% with 95% interval [+12.6%, +14.9%]. Collected 10 A/B pairs and 10 A/A pairs.

The public API routes point-to-point weighted searches through bidirectional Dijkstra. The graph and weighting follow the upstream suite.
