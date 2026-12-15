# Pre-merge readiness — research branch, not accepted

The branch contains an operational research slice with structural and one-dimensional thermal analyses, bounded case studies, field exports and artifact checks. It is not ready for M4 acceptance or merge.

## Mandatory gaps

- A 3D affine manufactured patch verifies the specific displacement boundary/linear tet assembly; it is not an independent solver and does not verify bracket behavior, traction discretization or physical material behavior. The bracket remains mesh-sensitive and its decision remains indeterminate.
- No case-scoped positive convergence gate exists for general component requirements. The 1D conduction comparison is scoped to its exact analytical assumptions and is not physical validation.
- Common orchestration still wraps legacy route-specific schemas; failure handling, semantic bindings, resume/recovery, source-authenticated evidence and independent security review are incomplete.
- Material catalog entries are synthetic references, not certified grades; dimensional screening is not a manufacturing process simulation. No general drawing interpretation, CFD, dynamics, production qualification or physical experiment.
- Prior branch changes include website files from an earlier batch; this campaign must not deploy or merge them. No license/legal or independent scientific audit is asserted.

Before requesting approval to merge, establish a verified numerical path with appropriate case-specific scope, additional independent comparisons, complete negative/integration tests, reproducible environment and provenance, plus independent review. Keep M4 open, PR draft and physical/design acceptance unassessed.

## Independent-reference continuation

The branch now includes an independent scikit-fem formulation, a same-geometry bracket comparison and a separate analytical axial-bar numerical reference with a case-scoped decision. These reduce specific numerical gaps but do not close M4: the bracket must satisfy its predeclared criteria before that metric can receive a positive numerical decision; two P2 meshes do not prove general convergence; physical validation and general provenance/interrupt recovery remain absent. The positive axial result is limited to the defined synthetic bar and is not component approval.

The existing PR still includes `index.html` changes relative to `main` from an earlier batch. For a possible future review, prepare a separate docs/backend-only candidate that excludes the frontend diff, verify its exact diff and evidence on its own head, then obtain management and independent review. Do not reset the current PR or merge/deploy as part of this work. Historical architecture SVGs and authorized documentation remain intact.

## Adaptive continuation

The P1/P2 planner now executes and verifies a bounded matched-metric sequence, including a predeclared refinement trigger and an additional quadratic manufactured patch. This is a limited research workflow, not M4 closure. The P2 implementation and its manufactured test share scikit-fem, geometry is linear and has not undergone a geometry-convergence study, and no physical validation has been performed. Automatic interrupted-run recovery and generalized method orchestration remain open. Do not interpret stable P2 trends as bracket design approval.
