# IVES — Intelligent Virtual Engineering System

IVES is an evidence-oriented engineering assessment research project. Its V7 proof of concept generates a public bracket, creates a STEP and tetrahedral mesh using Gmsh/OpenCASCADE, and runs a custom SciPy linear-elastic FEM. A separate legacy 2D FEM / Monte Carlo demo is retained. Results are demonstrations, not engineering qualification or proof of physical accuracy.

## Status

The `ives` Python package provides an initial typed dossier, input validation, explicit workflow planning, adapter availability registry, command execution and evidence/report checks. It does **not** yet connect arbitrary dossiers to legacy solvers, persist cases, validate physical results, or provide a connected web backend. Legacy entry points are unchanged. The root website is a static guide and published-demo viewer: it cannot upload or run analyses.

| Capability | Status |
| --- | --- |
| Gmsh/OpenCASCADE and SciPy FEM 3D | V7 demonstration; locally rerun in WO-001 |
| SciPy 2D FEM / Monte Carlo | Legacy standalone implementation; not rerun in WO-001 |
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
