# Exploratory 2D cantilever comparison protocol

Before the next clean-source campaign, run `python -m ives.chain beam examples/beam/dossier.json --output RUNS` with 100 mm length, 20 mm height, 4 mm width, E=2000 MPa, and 10 N transverse end force. Compare its maximum nodal displacement magnitude to Euler-Bernoulli end deflection `4 F L^3/(E b h^3) = 0.625 mm`. The exploratory difference threshold is 5%; this is a repeat of a previously observed comparison, not a blinded or independent pre-registered benchmark. The 2D finite-element result is a maximum magnitude, not exactly the analytical tip component, and has differing load distribution and shear treatment. It cannot establish 3D bracket accuracy or physical validation.

Bound to default mesh, 180-second solver timeout and default 10,000 Monte Carlo draws. A 5% agreement is not a convergence study. Report the actual difference and do not change this threshold after execution.
