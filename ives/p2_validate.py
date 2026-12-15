"""Read back an ASCII quadratic-tetra VTK and integrate its loaded-face field."""
from collections import Counter
from pathlib import Path
import math
import numpy as np

def inspect(path):
    lines=Path(path).read_text(encoding='ascii').splitlines()
    if len(lines)<10 or lines[2]!='ASCII' or lines[3]!='DATASET UNSTRUCTURED_GRID':raise ValueError('invalid VTK header')
    i=4;words=lines[i].split();
    if words[0]!='POINTS':raise ValueError('missing points')
    n=int(words[1]);i+=1;points=np.array([[float(v) for v in x.split()] for x in lines[i:i+n]]);i+=n
    words=lines[i].split();
    if words[0]!='CELLS':raise ValueError('missing cells')
    m=int(words[1]);i+=1;raw=[[int(v) for v in x.split()] for x in lines[i:i+m]];i+=m
    if len(raw)!=m or any(len(x)!=11 or x[0]!=10 for x in raw):raise ValueError('invalid quadratic connectivity')
    cells=np.array([x[1:] for x in raw]);
    if cells.min()<0 or cells.max()>=n:raise ValueError('cell point outside mesh')
    if lines[i].strip()!=f'CELL_TYPES {m}':raise ValueError('missing cell types')
    i+=1
    if any(x.strip()!='24' for x in lines[i:i+m]):raise ValueError('not quadratic tetrahedra')
    i+=m
    if lines[i].strip()!=f'POINT_DATA {n}' or lines[i+1].strip()!='VECTORS displacement_mm double':raise ValueError('missing displacement vector')
    i+=2;displacements=np.array([[float(v) for v in x.split()] for x in lines[i:i+n]]);i+=n
    if lines[i].strip()!=f'CELL_DATA {m}' or lines[i+1].strip()!='SCALARS cell_mean_von_mises_MPa double 1' or lines[i+2].strip()!='LOOKUP_TABLE default':raise ValueError('missing cell stress')
    i+=3;stress=np.array([float(x) for x in lines[i:i+m]])
    if points.shape!=(n,3) or displacements.shape!=(n,3) or len(stress)!=m or not np.isfinite(points).all() or not np.isfinite(displacements).all() or not np.isfinite(stress).all():raise ValueError('invalid field dimensions or values')
    edge_map={(0,1):4,(1,2):5,(0,2):6,(0,3):7,(1,3):8,(2,3):9}
    for (a,b),edge in edge_map.items():
        if not np.allclose(points[cells[:,edge]],(points[cells[:,a]]+points[cells[:,b]])/2,rtol=0,atol=1e-8):raise ValueError('quadratic midpoint mismatch')
    faces=((0,1,2),(0,1,3),(0,2,3),(1,2,3));counts=Counter();face_ref={}
    for ci,cell in enumerate(cells):
        for f in faces:
            key=tuple(sorted(int(cell[x]) for x in f));counts[key]+=1;face_ref[key]=(ci,f)
    xmax=float(points[:,0].max());surface=0.;integral=0.
    for key,count in counts.items():
        if count!=1 or not all(np.isclose(points[v,0],xmax,atol=1e-6,rtol=0) for v in key):continue
        ci,f=face_ref[key];xyz=points[list(key)];a=float(np.linalg.norm(np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]))/2)
        edgeids=[cells[ci,edge_map[tuple(sorted(pair))]] for pair in ((f[0],f[1]),(f[1],f[2]),(f[0],f[2]))]
        surface+=a;integral+=a*float(np.mean(displacements[edgeids,2]))
    if surface<=0:raise ValueError('loaded surface missing')
    return {'vtk_points':n,'vtk_cells':m,'surface_area_mm2':surface,'mean_uz_mm':integral/surface,'max_cell_mean_von_mises_mpa':float(stress.max()),'max_nodal_displacement_mm':float(np.linalg.norm(displacements,axis=1).max())}
