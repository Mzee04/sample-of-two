# NetworkX #9002

Speed up chain_decomposition and bridges 2.5x to 4x by dropping the intermediate DiGraph — 0.79 ms to 0.22 ms for Bridges in G(n,m), n=100, m=300

**OVERSTATED**. the adjusted interval clears the measured A/A noise floor.

Measured +64.2% with 95% interval [+63.3%, +65.5%]. Collected 10 A/B pairs and 10 A/A pairs.

The published row did not include a seed. This reproduction pins seed 42.
