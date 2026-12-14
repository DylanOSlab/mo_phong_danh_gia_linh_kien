# Architecture and boundaries

The current foundation is an incremental modular monolith, not a connected engineering platform. `ives.core` defines dossier quantities and provenance, deterministic identity, ordered dependency planning, an adapter registry, execution result recording, and a conservative evidence/report interface. Case persistence, solver invocation from cases, artifact integrity checking, verification workflows, AI providers and the web backend remain future work. The execution helper is not a sandbox and must only run trusted commands.

The V7 scripts remain separate: Gmsh generates the synthetic STEP and tetrahedra; SciPy solves linear elasticity; the orchestration script records simple checks. The independent 2D/Monte Carlo script is not a step in that 3D case. Planned adapters are unavailable and are rejected by the planner.

A SHA-256 case ID binds declared dossier fields; it does not validate geometry contents by itself. The evidence helper requires a matching case ID and declared result hash, but does not recompute the artifact hash or authenticate the solver. Treat all evidence as unverified until those gaps are closed.

## Experimental connected 3D chain

`python -m ives.chain run examples/bracket/dossier.json --output ./runs` reads a structured dossier and text note, snapshots STEP and text, generates case/run IDs, validates a narrow set of numeric values and supported boundary conditions, invokes the existing Gmsh and SciPy scripts sequentially in a per-run directory, evaluates a declared maximum displacement threshold, writes a Vietnamese report and hashes artifacts. `python -m ives.chain verify ./runs/RUN_ID` recomputes hashes and checks case/run identifiers. The manifest is not signed; tampering with both content and manifest cannot be detected. Text extraction is literal, not semantic; no dimension-to-CAD reconciliation is implemented. The legacy 2D/Monte Carlo program remains separate.
