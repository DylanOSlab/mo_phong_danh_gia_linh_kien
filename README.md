# Mô phỏng & Đánh giá linh kiện — IVES

**Intelligent Virtual Engineering System** · Expanded M3 research prototype, progressing toward M4 Operational MVP. **M4 acceptance: NOT MET.** The development branch remains draft; no merge or deployment is authorized.

## Adaptive multi-method research continuation

[![Adaptive structural workflow](docs/ives-architecture-m4-adaptive.svg)](docs/ives-architecture-m4-adaptive.svg)

A bounded planner executes matched P1 and P2 bracket calculations, adds a third mesh when declared thresholds require it, and records solver fields, resources, case provenance and replayable evidence. A separate non-affine manufactured patch exercises the quadratic formulation. This is research scope, not general adaptive orchestration: the same scikit-fem library is used by the P2 path and patch, geometry convergence and physical validation are unproven, interruption checkpoints do not yet resume automatically, and bracket acceptance remains **INDETERMINATE**. See [capabilities](docs/capabilities.md), [verification](docs/verification.md), and [pre-merge readiness](docs/premerge_readiness.md).

## Independent reference and scoped decisions — latest research snapshot

[![IVES independent reference research architecture](docs/ives-architecture-m4-independent.svg)](docs/ives-architecture-m4-independent.svg)

This is a new versioned research diagram; the earlier M3 and thermal snapshots below are preserved. The axial numerical decisions apply only to the documented synthetic reference case and are not design approval. The bracket remains indeterminate.

## Current visual architecture — Sơ đồ kiến trúc hiện tại

[![IVES structural and thermal research architecture](docs/ives-architecture-thermal-50024d06.svg)](docs/ives-architecture-thermal-50024d06.svg)

The diagram represents the demonstrated research scope of clean source revision [`b7711d55`](https://github.com/DylanOSlab/mo_phong_danh_gia_linh_kien/tree/b7711d55a4b55d56a16ab699e9ba95534fd78e77) and published evidence revision [`50024d06`](https://github.com/DylanOSlab/mo_phong_danh_gia_linh_kien/tree/50024d06d98352cac8da99b87616c7008b184749). The three pillars are a functional explanation, not three completed standalone services. For an accessible Vietnamese explanation, see [IVES architecture and current status](docs/architecture_m4_thermal_vn.md). The [historical M3 diagram](docs/ives-architecture-m3-9a26d243.svg) is retained.

**Evidence:** [Campaign report](evidence/wo001/campaign_b771/CAMPAIGN_VI.md) · [Integrated structural–thermal assessment](evidence/wo001/campaign_b771/REPORT_VI.md) · [Portable evidence](evidence/wo001/campaign_b771/) · [Pre-merge readiness](docs/premerge_readiness.md) · [Capability inventory](docs/capabilities.md).

## Current status

IVES is an evidence-oriented engineering assessment research project. A shared CLI processes supported STEP, text-bearing PDF/TXT, structured JSON and measurement CSV dossiers, calls applicable geometry, structural and steady 1D thermal routes, and produces an integrated Vietnamese report and evidence package. It retains the original V7 tools. The current core still wraps legacy route-specific schemas, not a fully generalized engineering orchestrator.

| Pillar | Demonstrated capabilities | Important limits |
| --- | --- | --- |
| Engineering | CAD geometry, 3D/2D FEM, optional steady 1D conduction, declared measurement intervals, rectangular-stock screening, VTK stress/displacement fields | No thermomechanical coupling, general drawing interpretation, material certification, physical validation or manufacturing approval |
| Science | Manufactured affine 3D patch, analytical 1D thermal comparison, equal-nodal versus surface-traction studies, three-mesh refinement, 2×2 DOE, analytical beam Monte Carlo | Patch only, not independent solver validation; bracket remains UNSTABLE; general structural requirement decisions remain INDETERMINATE |
| Intelligence | Bounded document reconciliation, synthetic material-reference checks, rule-based evidence-linked investigation suggestions | No configured AI provider; adaptive selection is restricted to the declared bracket protocol |
| Evidence and operations | Run-specific artifacts, partial semantic verification, SHA-256 manifests, isolated pinned main dependencies, V7 regressions | Unsigned manifests do not authenticate origin; full provenance, recovery and independent review remain incomplete |

The preceding structural–thermal campaign reported 22 passed tests and one optional VTK-reader test skipped in its isolated Python environment; the independent-reference continuation has separate evidence and test results. The benchmark checks and reported results are scoped to synthetic examples. The website remains frozen and is not connected to the new assessment service.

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

The current research workflow accepts a bounded set of component dossiers and executes explicitly supported analyses. The V7 fixed synthetic bracket remains available as a historical regression example. General-purpose dossier interpretation and generalized goal-driven orchestration remain future work; the bracket has a bounded adaptive route. A successful run and force balance are not a mesh convergence study, experimental validation, safety determination, or approval to manufacture. AI is not a substitute for numerical solvers or engineering review.

## Layout

- `ives/`: initial dossier, planning and evidence contracts.
- `cad/`, `structural/`, `pipeline/`, `demo/`: preserved V7 execution paths.
- `*_results/latest/`, `demo_results/history/`: published historical examples; do not overwrite.
- `index.html`: static Vietnamese-facing introduction and links.
- `docs/`: migration, verification, architecture and capability inventory.
- `.github/workflows/`: V7 Actions; some publish generated results.

For changes, use a branch, run the tests and relevant numerical workflows on isolated public samples, document deviations and evidence, and open a pull request. See [architecture](docs/architecture.md), [migration](docs/migration.md), [capability registry](docs/capabilities.md), and [verification](docs/verification.md).

## Historical WO-001 structural chain (legacy entry point)

Run one supported synthetic structured dossier end-to-end:

```sh
python -m pip install numpy scipy gmsh
python -m ives.chain run examples/bracket/dossier.json --output ./runs
python -m ives.chain verify ./runs/RUN_ID
```

The CLI accepts a JSON dossier with explicit units in field names, one STEP/STP and one UTF-8 `.txt` technical note in the dossier directory. It snapshots inputs, imports and meshes the actual STEP, invokes the existing 3D FEM, and produces a Vietnamese report and SHA-256 manifest in a unique run directory. Load must be `-Z` at `x_max` and clamp at `x_min`. Do not use untrusted data for production: intake is deliberately narrow and the FEM is research code. Checksums detect changes relative to the manifest; they do not authenticate a modified manifest.

Two actual synthetic run packages are in `evidence/wo001/e01` and `evidence/wo001/e02`. They were executed with a dirty working tree based on the previous PR head; each package records the chain source hash. These are illustrative demonstrations, not engineering approval. At this historical milestone, document interpretation, drawing-to-CAD conflict detection, analytical benchmarks and integrated 2D/Monte Carlo were incomplete; later bounded capabilities are summarized above. Website work is frozen.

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

## Independent structural comparison and scoped reference

`python -m pip install -r requirements-reference.txt` enables the optional scikit-fem reference. `python -m ives.chain compare3d examples/bracket_surface/dossier.json --protocol examples/independent_protocol.json --output ./studies` compares P1/P2 and production P1 on the same mesh, uniform traction and area-mean end-displacement metric. `python -m ives.chain axial3d --protocol examples/axial_reference_protocol.json --output ./studies` runs a separate analytical roller-supported bar. The axial result supports an identity/digest-bound numerical comparison **only for that synthetic reference**; bracket numerical status must follow its own study. See [reference protocol](docs/independent_reference_protocol.md), [runbook](docs/runbook.md), and [pre-merge readiness](docs/premerge_readiness.md).
