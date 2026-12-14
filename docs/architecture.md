# Architecture and boundaries

The current foundation is an incremental modular monolith, not a connected engineering platform. `ives.core` defines dossier quantities and provenance, deterministic identity, ordered dependency planning, an adapter registry, execution result recording, and a conservative evidence/report interface. Case persistence, solver invocation from cases, artifact integrity checking, verification workflows, AI providers and the web backend remain future work. The execution helper is not a sandbox and must only run trusted commands.

The V7 scripts remain separate: Gmsh generates the synthetic STEP and tetrahedra; SciPy solves linear elasticity; the orchestration script records simple checks. The independent 2D/Monte Carlo script is not a step in that 3D case. Planned adapters are unavailable and are rejected by the planner.

A SHA-256 case ID binds declared dossier fields; it does not validate geometry contents by itself. The evidence helper requires a matching case ID and declared result hash, but does not recompute the artifact hash or authenticate the solver. Treat all evidence as unverified until those gaps are closed.
