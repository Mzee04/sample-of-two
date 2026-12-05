# NetworkX #8756

Speed up the residual flow reset in `edmonds_karp` and simplify the `minimum_cut` partition — 0.476 s to 0.350 s for Gomory–Hu tree on G(n,p), n=300, p=0.05, randomized capacities

**CONFIRMED**. the adjusted interval clears the measured A/A noise floor.

Measured +37.5% with 95% interval [+36.6%, +39.5%]. Collected 10 A/B pairs and 10 A/A pairs.

The published seed and capacity distribution are unspecified. The reproduction uses seed 42 and uniform integer capacities from 1 to 100. Verification checks the tree and cut-equivalent path minima.
