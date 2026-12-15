# Operational assessment runbook

Use Python 3.12 with Gmsh, NumPy, SciPy, Matplotlib and pypdf; system OpenGL libraries may be needed for Gmsh. Tested versions are recorded in runs. Use a local virtual environment and synthetic or public data only.

```
python -m pip install numpy scipy gmsh matplotlib pypdf
python -m ives.chain assess examples/beam_pdf/dossier.json --output ./runs
python -m ives.chain verify ./runs/RUN_ID
python -m ives.chain study examples/study.json --output ./studies
python -m ives.chain verify ./studies/STUDY_ID
python -m unittest discover -s tests -v
```

The common dossier supports a STEP and a text-bearing PDF or UTF-8 note, structured material/load/requirements and explicit analyses. Supported note statements are overall dimensions with `Units: mm`, and optionally `Young modulus: ... MPa`, `Load: ... N`, `Max displacement: ... mm`; duplicates, unsupported units and conflicts are rejected. Extracted PDF facts have page and line. Scans, arbitrary drawings, GD&T, holes and unstated material/load facts are not interpreted. The declared tolerance applies to bounding-box dimensions only. A requested beam model requires a declared rectangular prismatic applicability and actual CAD bounding-volume screening; it is an approximation, not a proof of physical equivalence. Reported uncertainty describes an analytical beam model, not 3D failure. The 3D requirement decision is INDETERMINATE absent case-matched convergence evidence. Hash manifests are unsigned and do not establish authenticity. `inputs/replay.json` can be used as a new input and produces a new case ID because filenames change.

A study performs at most ten sequential case runs. Check `results.json` for per-case blocked status. `failure.json` records errors after component-run allocation. The old `run` and `beam` entry points remain supported. Do not execute old publishing workflows without inspection; this PR does not authorize deployment or merge.

## M4 research extensions

```
python -m pip install -r requirements.txt
python -m ives.chain assess examples/beam_pdf/dossier.json --output ./runs
python -m ives.chain refine examples/bracket/dossier.json --protocol examples/refinement_protocol.json --output ./studies
python -m ives.chain doe examples/beam_a/dossier.json --protocol examples/doe_protocol.json --output ./studies
python -m ives.chain verify ./studies/STUDY_ID
```

Refinement protocol requires exactly three descending target sizes >=2 mm, the fixed supported solver/load/constraint and a predeclared relative-change threshold. Its `STABLE_TREND_ONLY` is not numerical verification; no positive engineering gate is enabled. The 2×2 DOE varies only declared force and modulus; explicit source-document conflicts are blocked. Tests of measurement intervals use synthetic data; readings must specify axis, measured value, uncertainty and source. Bounds use the dossier's declared dimensional tolerance and do not establish calibration or product conformance. Field VTK contains real nodal displacement and element stress, but visualization is not physical validation. An optional beam route is blocked for nonrectangular geometries or failed simple slenderness screening while retaining 3D results.

## Current campaign

```
python -m ives.chain benchmark3d --protocol examples/benchmark3d_protocol.json --output ./studies
python -m ives.chain refine examples/bracket_surface/dossier.json --protocol examples/surface_refinement_protocol.json --output ./studies
python -m ives.chain assess examples/beam_pdf/dossier.json --output ./runs
python -m ives.chain verify ./studies/STUDY_ID
```

The sample common dossier requests structural, beam and independent steady 1D thermal analyses. The 3D manufactured benchmark uses exact affine boundary displacement, not the bracket's traction boundary; its positive comparison cannot be applied to bracket requirements. See the model limitations and pre-merge readiness document.

## Independent 3D reference and scoped decision

Install the optional reference adapter using `python -m pip install -r requirements-reference.txt`; the pinned scikit-fem version adds an independent assembly implementation while retaining SciPy and Gmsh. Execute:

```
python -m ives.chain compare3d examples/bracket_surface/dossier.json --protocol examples/independent_protocol.json --output ./studies
python -m ives.chain axial3d --protocol examples/axial_reference_protocol.json --output ./studies
python -m ives.chain verify ./studies/STUDY_ID
python -m ives.chain decide-axial ./studies/STUDY_ID --physical-id TRUSTED_CASE_ID --manifest-sha256 TRUSTED_MANIFEST_SHA256 --limit-mm 0.006 --requirement-source "synthetic reference"
```

For the bracket `decide3d` accepts the same externally trusted identifiers and compares only the supported area-mean z displacement metric. The study's current bracket evidence is INDETERMINATE; it is not a peak-displacement result. Verification reruns independent solves and requires the installed reference source to match its evidence snapshot. Exact external hash and identity establish consistency with what was supplied, not the authenticity of that channel. See [protocol and limitations](independent_reference_protocol.md).

## Bounded adaptive experiment

Install `requirements-reference.txt` in an isolated Linux environment with Gmsh's system dependencies. Run `python -m ives.chain adaptive examples/bracket_surface/dossier.json --protocol examples/adaptive_protocol.json --output runs`. This protocol uses subprocess resource limits, at most six P1/P2 attempts, and may consume about 0.7 GiB for the 2.5 mm P2 case. The saved `state.json` records completed steps but does not implement automatic resume after interruption. Review `report_vi.md`, `results.json`, VTK fields and the decision limitations; verify by replaying with the matching implementation and dependency versions. Run the manufactured non-affine patch separately with `python -m ives.chain p2-patch --protocol examples/p2_patch_protocol.json --output runs`.
