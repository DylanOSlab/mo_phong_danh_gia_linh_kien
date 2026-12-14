# Mô phỏng & Đánh giá linh kiện — IVES

## Visual architecture overview — Sơ đồ kiến trúc IVES

[![IVES architecture at the M3 structural research PoC milestone](docs/ives-architecture-m3-9a26d243.svg)](docs/ives-architecture-m3-9a26d243.svg)

This diagram explains the demonstrated M3 architecture at commit [`9a26d243`](https://github.com/DylanOSlab/mo_phong_danh_gia_linh_kien/tree/9a26d2438761c76fe95cbd2740a6df75de7c80be) in Vietnamese. It is a versioned snapshot, not a claim that all later branch changes have been verified. See [current architecture](docs/architecture.md), [capability inventory](docs/capabilities.md), and [PR #2](https://github.com/DylanOSlab/mo_phong_danh_gia_linh_kien/pull/2) for the evolving implementation. The operational MVP remains under review; this illustration is not engineering qualification.


IVES is an evidence-oriented engineering assessment research project. Its V7 proof of concept generates a public bracket, creates a STEP and tetrahedral mesh using Gmsh/OpenCASCADE, and runs a custom SciPy linear-elastic FEM. A separate legacy 2D FEM / Monte Carlo demo is retained. Results are demonstrations, not engineering qualification or proof of physical accuracy.

## Status

The `ives` Python package provides an initial typed dossier, input validation, explicit workflow planning, adapter availability registry, command execution and evidence/report checks. A narrow structured dossier route connects actual STEP geometry to the existing 3D solver and persists per-run artifacts. It does not support arbitrary dossiers, physical validation, or a connected web backend. Legacy entry points are unchanged. The root website is a static guide and published-demo viewer: it cannot upload or run analyses.

| Capability | Status |
| --- | --- |
| Gmsh/OpenCASCADE and SciPy FEM 3D | V7 demonstration; locally rerun in WO-001 |
| SciPy 2D FEM / Monte Carlo | Legacy solver connected for supported rectangular beam cases |
| Dossier validation and case planning | Foundation interfaces with unit tests; no user-facing persistence |
| Code_Aster, FreeCAD, OpenFOAM, MBDyn, OpenRadioss, OpenTURNS, ParaView, NVIDIA NIM | Unavailable; planned only |
| Engineering acceptance / physical validation | Not established |

## Running

Requires Python 3 and compatible NumPy, SciPy and Gmsh Python bindings and their system libraries. Use an isolated checkout: the legacy scripts write under `cad_results/`, `structural_results/`, and `pipeline_results/` and can overwrite working outputs. The tracked `latest/` and history snapshots are not modified by the local command.

```sh
python -m pip install numpy scipy gmsh
python pipeline/run_all.py
python demo/run_demo.py --help
python -m unittest discover -s tests -v
python -m http.server 8000
```

Open `http://localhost:8000/` for the static website. Existing GitHub Actions include publishing steps; inspect them before dispatching, especially when working on a branch. Never submit confidential CAD, credentials or proprietary data to this public repository.

## User journey and limitations

A future connected workflow will collect component geometry, material, requirements and measurements; assess missing or conflicting inputs; build a case plan; run supported solvers; and present traceable evidence and limitations. Today the available demonstration is a fixed synthetic bracket with explicit load and boundary assumptions. A successful run and force balance are not a mesh convergence study, experimental validation, safety determination, or approval to manufacture. AI is not a substitute for numerical solvers or engineering review.

## Layout

- `ives/`: initial dossier, planning and evidence contracts.
- `cad/`, `structural/`, `pipeline/`, `demo/`: preserved V7 execution paths.
- `*_results/latest/`, `demo_results/history/`: published historical examples; do not overwrite.
- `index.html`: static Vietnamese-facing introduction and links.
- `docs/`: migration, verification, architecture and capability inventory.
- `.github/workflows/`: V7 Actions; some publish generated results.

For changes, use a branch, run the tests and relevant numerical workflows on isolated public samples, document deviations and evidence, and open a pull request. See [architecture](docs/architecture.md), [migration](docs/migration.md), [capability registry](docs/capabilities.md), and [verification](docs/verification.md).

## Experimental structural chain (WO-001 continuation)

Run one supported synthetic structured dossier end-to-end:

```sh
python -m pip install numpy scipy gmsh
python -m ives.chain run examples/bracket/dossier.json --output ./runs
python -m ives.chain verify ./runs/RUN_ID
```

The CLI accepts a JSON dossier with explicit units in field names, one STEP/STP and one UTF-8 `.txt` technical note in the dossier directory. It snapshots inputs, imports and meshes the actual STEP, invokes the existing 3D FEM, and produces a Vietnamese report and SHA-256 manifest in a unique run directory. Load must be `-Z` at `x_max` and clamp at `x_min`. Do not use untrusted data for production: intake is deliberately narrow and the FEM is research code. Checksums detect changes relative to the manifest; they do not authenticate a modified manifest.

Two actual synthetic run packages are in `evidence/wo001/e01` and `evidence/wo001/e02`. They were executed with a dirty working tree based on the previous PR head; each package records the chain source hash. These are illustrative demonstrations, not engineering approval. Document interpretation, drawing-to-CAD conflict detection, analytical benchmarks, integrated 2D/Monte Carlo and broader solver support remain incomplete. Website work is frozen.

### Operational limitations discovered by mesh refinement

The example 10 N bracket has maximum displacement 0.1811, 0.3506 and 0.4499 mm at target mesh sizes 5, 3 and 2 mm respectively. Its comparison to the example 0.25 mm limit changes with the mesh; the result is **not converged** and cannot support an acceptance decision. The structural CLI checks declared overall dimensions against the CAD bounding box using a dossier-specified tolerance; it supports limited text-bearing PDF extraction and optional explicit material/load reconciliation, but does not assess holes. The saved `inputs/replay.json` can be rerun as a new case ID because the rewritten input filenames change the dossier bytes. Verify with optional `--expected-case` or `--expected-manifest` from an independent trusted channel; unsigned evidence is not an authenticity proof.

### Scientific decision and separate 2D beam route

For a 3D single-mesh run the `requirement.raw_comparison` is a numerical comparison only; `requirement.decision` is `INDETERMINATE`. No automatic path currently promotes a requirement decision to pass: verified numerical convergence for the specific case remains a prerequisite to implement. Dimension tolerance is an explicit `dimension_tolerance_mm` dossier field. Documents must contain exactly one supported overall dimension statement and explicit millimetre units.

A separate model is available through the same CLI: `python -m ives.chain beam examples/beam/dossier.json --output ./runs`. It executes the retained 2D plane-stress demo and separately samples analytical beam stress using explicit seed and coefficients of variation. Its probability is not a 3D component failure probability. Both route outputs can be checked with `python -m ives.chain verify ./runs/RUN_ID`. The manifests provide integrity relative to an unsigned manifest, not authentication. `demo/run_demo.py` keeps its original defaults and accepts an optional output directory and uncertainty parameters.

## Common component assessment and bounded study

For a supported synthetic rectangular beam, `python -m ives.chain assess examples/beam_pdf/dossier.json --output ./runs` performs the 3D and 2D/analytical uncertainty routes from one dossier and writes one Vietnamese report. `python -m ives.chain study examples/study.json --output ./studies` runs three cases sequentially. Verify an output with `python -m ives.chain verify ./runs/RUN_ID` (or a study ID). Install `pypdf` for text-bearing PDFs. This is a limited supported slice, not a general industrial assessment system. See [runbook](docs/runbook.md) and [capability inventory](docs/capabilities.md).

## Verification, dimensional checks and design experiments

`python -m ives.chain refine examples/bracket/dossier.json --protocol examples/refinement_protocol.json --output ./studies` runs three bounded meshes with a predeclared model, quantity, load/constraint and threshold. The report distinguishes stable trends from numerical verification: a mesh trend alone cannot certify a result or change the conservative requirement decision. `python -m ives.chain doe examples/beam_a/dossier.json --protocol examples/doe_protocol.json --output ./studies` runs a 2×2 load/modulus experiment. Both study outputs use the `verify` command.

A component dossier may supply an explicit CSV measurement file; the report compares axis measurements and declared uncertainties against declared tolerances without claiming calibration or conformity. A declared rectangular-stock minimum-dimension rule is a geometric screen, not a manufacturing simulation. `structural_fields.vtk` holds actual nodal displacement (mm) and cell von Mises stress (MPa), with the V7 order checked against mesh and CSV. Recommendations in `insights.json` use deterministic rules with evidence links; no AI provider is configured.

For an isolated installation use `python -m venv .venv`, activate it, then `python -m pip install -r requirements.txt`. The main Python packages are pinned; system libraries and transitive dependencies also affect reproducibility. See [runbook](docs/runbook.md).

## Manufactured 3D patch and bounded thermal research

`python -m ives.chain benchmark3d --protocol examples/benchmark3d_protocol.json --output ./studies` exercises the 3D tet4 assembly with an analytically prescribed affine displacement on every exterior face. Its positive numerical result is valid only for that manufactured patch and cannot approve the bracket. The original equal-nodal load remains the default; `load.distribution` may explicitly select `uniform_surface` to integrate a constant traction over boundary triangles.

The shared component assessment supports an explicitly requested `thermal_1d` steady conduction model for a screened rectangular bar with constant conductivity, specified end temperatures and insulated sides. It uses the dossier's declared synthetic inputs and compares its 1D discretization to the matching analytic line solution; no heat exchange, transient or thermomechanical coupling is modeled. The numerical comparison is not physical validation. See [Vietnamese architecture snapshot](docs/architecture_m4_thermal_vn.md) and [pre-merge readiness](docs/premerge_readiness.md).
