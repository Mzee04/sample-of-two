# NetworkX #7810

Faster `square_clustering` — 307 ms to 217 ms for Erdős–Rényi graph, 5,000 nodes, p=0.001

**CONFIRMED**. the adjusted interval clears the measured A/A noise floor.

Measured +58.9% with 95% interval [+58.5%, +59.6%]. Collected 10 A/B pairs and 10 A/A pairs.

The author gave no random seed. The reproduction pins seed 42.
