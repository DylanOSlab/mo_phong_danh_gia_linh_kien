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
