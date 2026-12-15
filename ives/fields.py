"""Export validated V7 tetrahedral displacement and stress fields to ASCII VTK."""
import csv
from pathlib import Path
import numpy as np

def export_fields(mesh, displacement_csv, stress_csv, output):
    import gmsh
    gmsh.initialize()
    try:
        gmsh.option.setNumber('General.Terminal',0);gmsh.open(str(mesh))
        tags, coords, _ = gmsh.model.mesh.getNodes(); xyz=np.asarray(coords).reshape(-1,3)
        mapping={int(tag):i for i,tag in enumerate(tags)}; types,_,conns=gmsh.model.mesh.getElements(3); tets=[]
        for typ,conn in zip(types,conns):
            if int(typ)==4: tets.extend([[mapping[int(k)] for k in row] for row in np.asarray(conn).reshape(-1,4)])
    finally: gmsh.finalize()
    with open(displacement_csv,newline='') as f: nodes=list(csv.DictReader(f))
    with open(stress_csv,newline='') as f: cells=list(csv.DictReader(f))
    if len(nodes)!=len(xyz) or len(cells)!=len(tets) or not tets: raise ValueError('field and mesh counts differ')
    uv=[];sig=[]
    for i,row in enumerate(nodes):
        if int(row['node_id'])!=i or not np.allclose([float(row[k]) for k in ('x_mm','y_mm','z_mm')],xyz[i],rtol=0,atol=1e-9): raise ValueError('node order/coordinate mismatch')
        uv.append([float(row[k]) for k in ('ux_mm','uy_mm','uz_mm')])
    for i,row in enumerate(cells):
        if int(row['element_id'])!=i: raise ValueError('element order mismatch')
        sig.append(float(row['von_mises_mpa']))
    if not np.isfinite(uv).all() or not np.isfinite(sig).all(): raise ValueError('non-finite fields')
    with Path(output).open('w',encoding='ascii') as f:
        f.write('# vtk DataFile Version 3.0\nIVES: geometry mm, displacement mm, von Mises MPa\nASCII\nDATASET UNSTRUCTURED_GRID\n')
        f.write(f'POINTS {len(xyz)} double\n')
        for p in xyz:f.write(' '.join(map(str,p))+'\n')
        f.write(f'CELLS {len(tets)} {len(tets)*5}\n')
        for t in tets:f.write('4 '+' '.join(map(str,t))+'\n')
        f.write(f'CELL_TYPES {len(tets)}\n'+'10\n'*len(tets))
        f.write(f'POINT_DATA {len(xyz)}\nVECTORS displacement_mm double\n')
        for v in uv:f.write(' '.join(map(str,v))+'\n')
        f.write(f'CELL_DATA {len(tets)}\nSCALARS von_mises_MPa double 1\nLOOKUP_TABLE default\n')
        for v in sig:f.write(str(v)+'\n')
    return {'points':len(xyz),'tetrahedra':len(tets),'units':{'displacement':'mm','von_mises':'MPa'},'mapping':'V7 node and element order checked against mesh and CSV'}
