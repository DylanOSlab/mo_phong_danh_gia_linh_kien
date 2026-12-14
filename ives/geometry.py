"""Geometry facts and explicitly declared rectangular stock screening."""
import math

def inspect(step,extent,volume,rule=None):
    import gmsh
    gmsh.initialize()
    try:
        gmsh.option.setNumber('General.Terminal',0);gmsh.model.add('inspection');gmsh.model.occ.importShapes(str(step));gmsh.model.occ.synchronize()
        volumes=gmsh.model.getEntities(3);faces=gmsh.model.getEntities(2)
        areas=[float(gmsh.model.occ.getMass(2,t)) for _,t in faces]
        solids=[float(gmsh.model.occ.getMass(3,t)) for _,t in volumes]
    finally:gmsh.finalize()
    if any(not math.isfinite(x) or x<=0 for x in areas+solids) or not math.isclose(sum(solids),volume,rel_tol=1e-6,abs_tol=1e-6):raise ValueError('geometry area/volume inspection mismatch')
    out={'solid_count':len(solids),'face_count':len(faces),'surface_area_mm2':sum(areas),'volume_mm3':sum(solids),'limitations':['face area includes all boundary surfaces','no topology, hole, or process verification']}
    if rule is not None:
        if not isinstance(rule,dict) or rule.get('kind')!='rectangular_stock_min_dimension' or not isinstance(rule.get('source'),str) or not rule['source'].strip():raise ValueError('unsupported geometry screening rule')
        limit=rule.get('min_mm')
        if isinstance(limit,bool) or not isinstance(limit,(int,float)) or not math.isfinite(limit) or limit<=0:raise ValueError('invalid screening threshold')
        box=math.prod(extent)
        if len(solids)!=1 or abs(sum(solids)-box)>max(.001*box,.01):out['rule']={'status':'NOT_APPLICABLE','reason':'not a screened rectangular solid'}
        else:out['rule']={'status':'MET' if min(extent)>=limit else 'NOT_MET','min_bbox_dimension_mm':min(extent),'threshold_mm':limit,'source':rule['source'],'limitation':'rectangular stock dimension only; no manufacturing simulation or approval'}
    return out
