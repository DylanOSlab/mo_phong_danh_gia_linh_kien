"""Bounded axis-size comparison with declared uncertainty; no calibration claims."""
import csv, math
from pathlib import Path

def assess_measurements(path,nominal,tolerance):
    path=Path(path)
    if path.stat().st_size>100000: raise ValueError('measurement CSV exceeds limit')
    with path.open(newline='',encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
    if not rows or len(rows)>3: raise ValueError('provide one to three axis measurements')
    out=[];seen=set()
    for row in rows:
        if set(row)!={'axis','measured_mm','uncertainty_mm','source'}: raise ValueError('measurement columns must be axis, measured_mm, uncertainty_mm, source')
        axis=row['axis'].strip().lower()
        if axis not in ('x','y','z') or axis in seen or not row['source'].strip(): raise ValueError('invalid or duplicate measurement axis/source')
        seen.add(axis);measured=float(row['measured_mm']);u=float(row['uncertainty_mm'])
        if not math.isfinite(measured) or not math.isfinite(u) or measured<=0 or u<0: raise ValueError('invalid measurement or uncertainty')
        n=nominal['xyz'.index(axis)];difference=abs(measured-n)
        state='WITHIN_DECLARED_TOLERANCE' if difference+u<=tolerance else ('OUTSIDE_DECLARED_TOLERANCE' if difference-u>tolerance else 'INDETERMINATE')
        out.append({'axis':axis,'nominal_mm':n,'measured_mm':measured,'uncertainty_mm':u,'tolerance_mm':tolerance,'comparison':state,'source':row['source'],'note':'interval comparison only; calibration and conformance not established'})
    return out
