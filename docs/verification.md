# Verification record

Baseline commit `86a9e9cfd8a1e63744ae10e1b06a3018bc91329a`, isolated `git archive`, default `python pipeline/run_all.py`, Python with Gmsh 4.15.2, NumPy 2.3.5, SciPy 1.17.0, `OPENBLAS_NUM_THREADS=1`.

Observed: 440 nodes, 1169 tetrahedra, maximum displacement 0.18111754835466456 mm, maximum von Mises stress 1.1860164681865915 MPa, reaction balance residual 1.0893e-11 N. Six pipeline checks reported true. Published V7 `pipeline_results/latest/summary.json` reports the same counts, 0.1811175483548364 mm and 1.1860164681877314 MPa: differences below 2e-12 absolute in each reported quantity. This is a regression comparison, not independent numerical verification.

Boundary conditions: x-min nodes clamped, total 10 N in negative Z distributed on x-max nodes. Young modulus 2000 MPa and Poisson ratio 0.35 are demonstration assumptions. Four-node linear tetrahedra and point-distributed loads limit interpretation. No mesh convergence assessment, analytical benchmark or physical experiment was executed. No acceptance decision may be inferred.

`python -m unittest discover -s tests -v`: five tests passed covering dependency planning, unavailable adapters, invalid quantities, stale/failed evidence and command failure. The initial evidence contract does not calculate result checksums; it must not be treated as a verified evidence store. Full 2D/Monte Carlo regression, browser rendering, and real production data were not tested.

## Connected chain continuation (working tree on 3ca2e43)

E01 and E02 used the same synthetic STEP with a 10 N and 20 N load respectively. Result packages: `evidence/wo001/e01` and `evidence/wo001/e02`. E01 maximum displacement 0.18111754835466456 mm, stress 1.1860164681865915 MPa; E02 0.36223509670932913 mm and 2.372032936373183 MPa. Both use 440 nodes and 1169 tets. This expected linear scaling is a behavioral check, not an independent benchmark. Versions and per-step logs are included. The source revision field identifies the base Git revision; runs were executed from a dirty tree and the executed `ives/chain.py` hash is recorded in each assessment.

`python -m unittest discover -s tests -v`: seven passed including tampered/missing artifact, invalid hash, missing material, unsupported boundary and prior foundation cases. The standalone `demo/run_demo.py` was run on an isolated copy: 185 nodes, 308 triangles, FEM maximum displacement 0.0006151563336229854 m, 10,000 analytical Monte Carlo samples, exceedance probability 0.003 for the illustrative threshold. It remains a disconnected legacy route. No analytical reference benchmark, mesh sensitivity study, document geometry conflict check, or physical validation was executed.

## WO-001 mesh sensitivity and analytical comparison (continuation)

Three runs of the same synthetic bracket, 10 N, vary only the Gmsh mesh-size parameter. The 5 mm, 3 mm and 2 mm runs have respectively (440, 1169), (1488, 5082) and (3876, 15397) nodes/tetrahedra. Peak displacement is respectively 0.1811175484, 0.3505894262 and 0.4498524659 mm; peak von Mises stress is 1.1860164682, 2.0027143303 and 2.6802670408 MPa. Displacement changes +93.6% and +28.3% on successive refinements. The displacement threshold of 0.25 mm changes sides; these meshes do not establish convergence and the earlier threshold comparison is not a reliable engineering finding. Stress maxima may also be mesh-sensitive due to load/support idealization. The mesh setting is a target size, not a bound on element edge length.

A separate legacy 2D cantilever model (not the bracket and not the 3D route) was compared to the Euler-Bernoulli tip displacement formula 4FL^3/(E t H^3). With L=100 mm, H=20 mm, t=4 mm, E=2000 MPa, F=10 N the analytical prediction is 0.625 mm; the legacy FEM maximum nodal displacement is 0.6151563 mm, 1.575% lower. A 5% exploratory tolerance would accept this comparison, but it was not specified before the run and this comparison is not a formal benchmark pass. Pointwise maximum displacement vs tip deflection, shear and load distribution differ. No physical validation is implied.

## Scientific decision gate

New 3D runs preserve the numeric above/below comparison but set the requirement decision to INDETERMINATE because no scope-matched convergence proof exists. This applies even when a single-mesh value is below the limit. No physical validation or design acceptance follows. The 3D solver now records actual fixed and loaded node tags, total force and moment, and the equal-node load representation, enabling investigation of changes across meshes. A definitive separation of mesh discretization and evolving load representation has not yet been completed. The supported 2D route uses the legacy solver and distinct analytical Monte Carlo; it is not an independent verification of the 3D bracket.

## M4 research protocol

`examples/refinement_protocol.json` declares 5/3/2 mm target sizes, 5% relative-change threshold, max-displacement metric, legacy tet4 solver, equal nodal end load and x-min clamp before the next clean rerun. A stable trend is not called verified: benchmark and model/load verification remain necessary. The existing 3D decision stays INDETERMINATE. The DOE protocol prespecifies force 5/10 N and modulus 2000/4000 MPa. VTK must be independently read and checked against solver point/cell counts and peak stress. Axis measurement uncertainty intervals use synthetic data and declared tolerance; they do not establish calibration. SHA-256 manifests remain unsigned.

## 3D manufactured affine patch and surface traction

The predeclared `examples/benchmark3d_protocol.json` uses a 20×10×10 mm box, E=2000 MPa, nu=0.3, prescribed affine uniaxial strain 0.001 on all exterior faces, and two Gmsh target sizes 5 and 3 mm. The exact field is u=(eps*x, -nu*eps*y, -nu*eps*z), with von Mises stress E*eps=2 MPa. Allowed errors are 1e-9 mm displacement and 1e-7 MPa stress; positive status is restricted to this patch and its scope. Solver and analytical solutions are distinct computations but share the numerical implementation under test; this is not an independent solver or physical validation.

`uniform_surface` integrates triangular surface loads; `equal_nodal` is the preserved V7 default. The surface refinement protocol retains 5/3/2 mm and a 5% threshold; metrics and actual resultant moments must be read before drawing conclusions. The 1D thermal numerical comparison checks only steady constant-k conduction with insulated sides and specified endpoint temperatures.

## Independent matched 3D comparison and axial reference

The bounded `compare3d` route uses scikit-fem P1/P2 assembly on the same Gmsh meshes and physical x-min clamp / uniform x-max traction as the IVES production P1 solver. It compares area-mean displacement at the loaded face, not peak displacement. Its evidence verifier checks the scope and bytes, recomputes the production surface integral and reruns the reference solves with the matching installed source and version. It is not an independent physical test, and two meshes do not establish convergence on their own. Acceptance thresholds and resource limits are recorded in `examples/independent_protocol.json`; coarse P2 was already observed in an exploratory pilot before the protocol was written.

A separate `axial3d` reference solves a synthetic roller-supported bar with scikit-fem P1/P2 and checks the area-mean end displacement against FL/(EA); its scope and protocol are documented in `independent_reference_protocol.md`. A scoped numerical gate can provide MET, NOT_MET or INDETERMINATE for that exact reference case when an independently provided case identity and manifest digest match. The benchmark had been piloted previously. Neither the positive numerical reference decision nor the affine patch implies that the bracket is validated or that any component is safe.

## Adaptive P1/P2 and non-affine patch

Use `python -m ives.chain adaptive examples/bracket_surface/dossier.json --protocol examples/adaptive_protocol.json --output runs` and `python -m ives.chain p2-patch --protocol examples/p2_patch_protocol.json --output runs`; verify each resulting directory with `python -m ives.chain verify RUN_DIRECTORY`. The adaptive verifier supports `--expected-case` for its physical case digest and `--expected-manifest` for a digest obtained through a trusted channel. It checks artifact hashes, scoped cases, output fields and re-executes the P2 solver. Hashes alone do not establish authenticity, and replay with the same library does not constitute independent verification. The manufactured solution is quadratic in x, with a matching body force and prescribed exterior displacement, and checks that this restricted non-affine problem is reproduced; it does not prove the bracket model or material. P2 uses a linear geometric mesh and a stable displacement trend does not establish geometric convergence, peak-stress convergence, experimental validation or design acceptance.
