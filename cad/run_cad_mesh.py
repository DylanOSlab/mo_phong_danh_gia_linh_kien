#!/usr/bin/env python3
"""V6: real STEP CAD roundtrip and 3D tetra meshing with Gmsh OCC.
Demo input is a generated, public bracket with a through-hole; no user CAD upload.
"""
import argparse
import json
import math
import os
from pathlib import Path
import numpy as np
import gmsh

parser = argparse.ArgumentParser()
parser.add_argument('--step', type=str, default='', help='Existing STEP file on runner, optional')
parser.add_argument('--mesh-mm', type=float, default=5.0)
parser.add_argument('--output', type=str, default='cad_results')
a = parser.parse_args()
if not math.isfinite(a.mesh_mm) or not 1 <= a.mesh_mm <= 20:
    parser.error('mesh-mm must be between 1 and 20')
out = Path(a.output).resolve(); out.mkdir(parents=True, exist_ok=True)
source = Path(a.step).resolve() if a.step else None
if source and (not source.is_file() or source.suffix.lower() not in ('.step', '.stp')):
    parser.error('STEP input does not exist or is not STEP/STP')

gmsh.initialize()
try:
    gmsh.option.setNumber('General.Terminal', 1)
    gmsh.option.setNumber('Mesh.MeshSizeMin', a.mesh_mm)
    gmsh.option.setNumber('Mesh.MeshSizeMax', a.mesh_mm)
    gmsh.option.setNumber('Mesh.MshFileVersion', 4.1)
    gmsh.model.add('v6_cad')
    if source:
        gmsh.model.occ.importShapes(str(source))
        input_kind='provided_STEP_on_runner'
        step_file=source
    else:
        # All dimensions in mm. Plate 80 x 40 x 8 with a 12 mm through-hole.
        plate=gmsh.model.occ.addBox(0,0,0,80,40,8)
        hole=gmsh.model.occ.addCylinder(20,20,-1,0,0,10,6)
        gmsh.model.occ.cut([(3,plate)],[(3,hole)],removeObject=True,removeTool=True)
        gmsh.model.occ.synchronize()
        step_file=out/'bracket_demo.step'
        gmsh.write(str(step_file))
        gmsh.clear()
        gmsh.model.add('v6_imported_STEP')
        gmsh.model.occ.importShapes(str(step_file))
        input_kind='generated_public_demo_STEP'
    gmsh.model.occ.synchronize()
    volumes=gmsh.model.getEntities(3)
    if not volumes:
        raise RuntimeError('No 3D solid found. Check STEP watertightness and topology.')
    # Require positive OCC solid volumes before meshing.
    solid_volumes=[gmsh.model.occ.getMass(3,tag) for _,tag in volumes]
    if any(not math.isfinite(v) or v<=0 for v in solid_volumes):
        raise RuntimeError('Invalid or zero-volume CAD solid')
    bounds=gmsh.model.getBoundingBox(-1,-1)
    gmsh.model.mesh.generate(3)
    gmsh.write(str(out/'mesh3d.msh'))
    node_tags,xyz,_=gmsh.model.mesh.getNodes()
    elements=gmsh.model.mesh.getElements(3)
    type_ids,element_tags,connectivity=elements
    tet_count=0; min_quality=None; min_volume=None
    coords=np.asarray(xyz,dtype=float).reshape(-1,3)
    node_index={int(tag):i for i,tag in enumerate(node_tags)}
    # Count 4-node linear tetrahedra, compute signed volumes and a basic edge ratio.
    for typ,tags,conn in zip(type_ids,element_tags,connectivity):
        if int(typ)!=4: continue
        tet=np.asarray(conn,dtype=int).reshape(-1,4)
        tet_count+=len(tet)
        pts=coords[np.vectorize(node_index.__getitem__)(tet)]
        signed=np.linalg.det(np.stack([pts[:,1]-pts[:,0],pts[:,2]-pts[:,0],pts[:,3]-pts[:,0]],axis=1))/6
        # Orientation can vary with Gmsh connectivity; use absolute geometric volume.
        volumes_abs=np.abs(signed)
        min_volume=float(np.min(volumes_abs)) if min_volume is None else min(min_volume,float(np.min(volumes_abs)))
        edges=np.stack([np.linalg.norm(pts[:,i]-pts[:,j],axis=1) for i,j in [(0,1),(0,2),(0,3),(1,2),(1,3),(2,3)]],axis=1)
        ratios=edges.min(axis=1)/np.maximum(edges.max(axis=1),1e-12)
        min_quality=float(ratios.min()) if min_quality is None else min(min_quality,float(ratios.min()))
    if tet_count==0 or min_volume is None or min_volume<=1e-10:
        raise RuntimeError('No valid tetrahedra produced')
    report={
      'schema':'cad-mesh-v6','status':'completed','input_kind':input_kind,
      'tools':{'CAD_kernel':'Gmsh OpenCASCADE','mesher':'Gmsh','FreeCAD':'not_executed'},
      'units':'mm','mesh_size_mm':a.mesh_mm,'solid_count':len(volumes),
      'cad_volume_mm3':sum(solid_volumes),
      'bbox_mm':[round(float(x),3) for x in bounds],
      'nodes':len(node_tags),'tetrahedra':tet_count,
      'minimum_tetra_volume_mm3':min_volume,
      'minimum_edge_ratio':min_quality,
      'checks':{'solid_positive_volume':True,'tetra_positive_volume':True,'tetra_present':True},
      'artifacts':['mesh3d.msh']+(['bracket_demo.step'] if not source else []),
      'limitations':'Demo geometry or STEP on runner only. No FreeCAD executed, no solver simulation, no mesh convergence or certification.'
    }
    (out/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
finally:
    gmsh.finalize()
