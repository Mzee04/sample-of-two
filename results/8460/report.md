# NetworkX #8460

Optimize `_build_paths_from_predecessors` stack logic for 30-40% speedup — 0.190 s to 0.105 s for All shortest paths between opposite corners of a 10×10 grid

**OVERSTATED**. the adjusted interval clears the measured A/A noise floor.

Measured +35.1% with 95% interval [+34.8%, +35.6%]. Collected 10 A/B pairs and 10 A/A pairs.

The published table counts paths without retaining them. Verification checks the exact count.
