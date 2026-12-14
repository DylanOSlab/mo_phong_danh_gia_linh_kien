# Verification record

Baseline commit `86a9e9cfd8a1e63744ae10e1b06a3018bc91329a`, isolated `git archive`, default `python pipeline/run_all.py`, Python with Gmsh 4.15.2, NumPy 2.3.5, SciPy 1.17.0, `OPENBLAS_NUM_THREADS=1`.

Observed: 440 nodes, 1169 tetrahedra, maximum displacement 0.18111754835466456 mm, maximum von Mises stress 1.1860164681865915 MPa, reaction balance residual 1.0893e-11 N. Six pipeline checks reported true. Published V7 `pipeline_results/latest/summary.json` reports the same counts, 0.1811175483548364 mm and 1.1860164681877314 MPa: differences below 2e-12 absolute in each reported quantity. This is a regression comparison, not independent numerical verification.

Boundary conditions: x-min nodes clamped, total 10 N in negative Z distributed on x-max nodes. Young modulus 2000 MPa and Poisson ratio 0.35 are demonstration assumptions. Four-node linear tetrahedra and point-distributed loads limit interpretation. No mesh convergence assessment, analytical benchmark or physical experiment was executed. No acceptance decision may be inferred.

`python -m unittest discover -s tests -v`: five tests passed covering dependency planning, unavailable adapters, invalid quantities, stale/failed evidence and command failure. The initial evidence contract does not calculate result checksums; it must not be treated as a verified evidence store. Full 2D/Monte Carlo regression, browser rendering, and real production data were not tested.
