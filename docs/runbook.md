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
