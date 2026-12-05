# NetworkX #8023

Optimizing Dijkstra's paths to target (~50x faster for graphs with multiple-hops shortest path) — 0.408241 s to 0.014789 s for Single target at the far end of a 10,000-node path

**CONFIRMED**. the adjusted interval clears the measured A/A noise floor.

Measured +98.3% with 95% interval [+98.2%, +98.3%]. Collected 10 A/B pairs and 10 A/A pairs.

The author reported minimum times. This audit compares medians across independent processes.
