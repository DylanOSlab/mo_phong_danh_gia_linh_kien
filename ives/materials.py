"""Explicit illustrative material reference, never an inferred material property."""
import json,math
from pathlib import Path
CATALOG=Path(__file__).resolve().parents[1]/'data/materials_v1.json'
def reconcile(d):
    reference=d.get('material',{}).get('catalog_id')
    if reference is None:return None
    catalog=json.loads(CATALOG.read_text());record=catalog['materials'].get(reference)
    if record is None:raise ValueError('unknown material reference')
    mat=d['material']
    if not math.isclose(mat['young_mpa'],record['young_mpa'],rel_tol=1e-12) or not math.isclose(mat['poisson'],record['poisson'],rel_tol=1e-12):raise ValueError('material/catalog conflict')
    if 'thermal_1d' in d.get('analyses',[]) and not math.isclose(d.get('thermal',{}).get('conductivity_w_mk',-1),record['thermal_conductivity_w_mk'],rel_tol=1e-12):raise ValueError('thermal/catalog conflict')
    return {'schema':catalog['schema'],'revision':catalog['revision'],'id':reference,'record':record,'status':'REFERENCE_MATCH_ONLY_NOT_CERTIFICATION'}
