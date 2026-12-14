# Verification record

Baseline commit `86a9e9cfd8a1e63744ae10e1b06a3018bc91329a`, isolated `git archive`, default `python pipeline/run_all.py`, Python with Gmsh 4.15.2, NumPy 2.3.5, SciPy 1.17.0, `OPENBLAS_NUM_THREADS=1`.

Observed: 440 nodes, 1169 tetrahedra, maximum displacement 0.18111754835466456 mm, maximum von Mises stress 1.1860164681865915 MPa, reaction balance residual 1.0893e-11 N. Six pipeline checks reported true. Published V7 `pipeline_results/latest/summary.json` reports the same counts, 0.1811175483548364 mm and 1.1860164681877314 MPa: differences below 2e-12 absolute in each reported quantity. This is a regression comparison, not independent numerical verification.

Boundary conditions: x-min nodes clamped, total 10 N in negative Z distributed on x-max nodes. Young modulus 2000 MPa and Poisson ratio 0.35 are demonstration assumptions. Four-node linear tetrahedra and point-distributed loads limit interpretation. No mesh convergence assessment, analytical benchmark or physical experiment was executed. No acceptance decision may be inferred.

`python -m unittest discover -s tests -v`: five tests passed covering dependency planning, unavailable adapters, invalid quantities, stale/failed evidence and command failure. The initial evidence contract does not calculate result checksums; it must not be treated as a verified evidence store. Full 2D/Monte Carlo regression, browser rendering, and real production data were not tested.

## Connected chain continuation (working tree on 3ca2e43)

E01 and E02 used the same synthetic STEP with a 10 N and 20 N load respectively. Result packages: `evidence/wo001/e01` and `evidence/wo001/e02`. E01 maximum displacement 0.18111754835466456 mm, stress 1.1860164681865915 MPa; E02 0.36223509670932913 mm and 2.372032936373183 MPa. Both use 440 nodes and 1169 tets. This expected linear scaling is a behavioral check, not an independent benchmark. Versions and per-step logs are included. The source revision field identifies the base Git revision; runs were executed from a dirty tree and the executed `ives/chain.py` hash is recorded in each assessment.

`python -m unittest discover -s tests -v`: seven passed including tampered/missing artifact, invalid hash, missing material, unsupported boundary and prior foundation cases. The standalone `demo/run_demo.py` was run on an isolated copy: 185 nodes, 308 triangles, FEM maximum displacement 0.0006151563336229854 m, 10,000 analytical Monte Carlo samples, exceedance probability 0.003 for the illustrative threshold. It remains a disconnected legacy route. No analytical reference benchmark, mesh sensitivity study, document geometry conflict check, or physical validation was executed.
