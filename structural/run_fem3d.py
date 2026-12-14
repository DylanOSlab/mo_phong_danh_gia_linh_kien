#!/usr/bin/env python3
"""V6.1 linear elastic tetrahedral FEM on V6 Gmsh 3D mesh (demo, not Code_Aster)."""
import argparse, json, math
from pathlib import Path
import gmsh
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

p=argparse.ArgumentParser()
p.add_argument('--mesh',default='cad_results/mesh3d.msh')
p.add_argument('--out',default='structural_results')
p.add_argument('--young-mpa',type=float,default=2000)
p.add_argument('--poisson',type=float,default=0.35)
p.add_argument('--force-n',type=float,default=10)
p.add_argument('--load-mode',choices=['equal_nodal','uniform_surface'],default='equal_nodal')
p.add_argument('--manufactured-strain',type=float,default=None,help='Affine displacement patch test; not a component load case')
a=p.parse_args()
if not (math.isfinite(a.young_mpa) and 100<=a.young_mpa<=200000):p.error('Young 100..200000 MPa')
if not (math.isfinite(a.poisson) and 0<=a.poisson<0.49):p.error('Poisson 0..0.49')
if not (math.isfinite(a.force_n) and 0.1<=a.force_n<=1000):p.error('Force 0.1..1000 N')
if a.manufactured_strain is not None and not (math.isfinite(a.manufactured_strain) and 0<a.manufactured_strain<=0.01):p.error('manufactured strain must be >0 and <=0.01')
mesh=Path(a.mesh);out=Path(a.out);out.mkdir(exist_ok=True,parents=True)
if not mesh.is_file():raise FileNotFoundError(mesh)
gmsh.initialize()
try:
    gmsh.open(str(mesh))
    tags,flat,_=gmsh.model.mesh.getNodes()
    xyz=np.array(flat,dtype=float).reshape(-1,3)
    idmap={int(tag):i for i,tag in enumerate(tags)}
    types,_,conns=gmsh.model.mesh.getElements(3)
    tets=[]
    for typ,conn in zip(types,conns):
        if int(typ)==4:
            arr=np.asarray(conn,dtype=int).reshape(-1,4)
            tets.extend([[idmap[int(t)] for t in row] for row in arr])
finally:gmsh.finalize()
if not tets:raise RuntimeError('No 4-node tetrahedra in mesh')
tets=np.asarray(tets,dtype=int);N=len(xyz);E=a.young_mpa # N/mm2, mesh mm
nu=a.poisson
lam=E*nu/((1+nu)*(1-2*nu));mu=E/(2*(1+nu))
D=np.array([[lam+2*mu,lam,lam,0,0,0],[lam,lam+2*mu,lam,0,0,0],[lam,lam,lam+2*mu,0,0,0],[0,0,0,mu,0,0],[0,0,0,0,mu,0],[0,0,0,0,0,mu]])
rows=[];cols=[];vals=[];volumes=[];Bcache=[]
for tet in tets:
    X=xyz[tet]
    M=np.column_stack([np.ones(4),X])
    det=np.linalg.det(M);volume=abs(det)/6
    if volume<=1e-10:raise ValueError('Degenerate tetrahedron')
    grad=np.linalg.inv(M)[1:,:] # grad shape funcs: 3 x 4
    B=np.zeros((6,12))
    for j in range(4):
        gx,gy,gz=grad[:,j];k=3*j
        B[0,k]=gx;B[1,k+1]=gy;B[2,k+2]=gz
        B[3,k]=gy;B[3,k+1]=gx
        B[4,k+1]=gz;B[4,k+2]=gy
        B[5,k]=gz;B[5,k+2]=gx
    ke=volume*(B.T@D@B)
    dofs=(tet[:,None]*3+np.arange(3)).ravel()
    rows.extend(np.repeat(dofs,12));cols.extend(np.tile(dofs,12));vals.extend(ke.ravel())
    volumes.append(volume);Bcache.append(B)
K=coo_matrix((vals,(rows,cols)),shape=(3*N,3*N)).tocsr()
# Legacy load remains the default. The patch test prescribes exact affine displacement
# on all boundary nodes and solves interior DOFs with the same stiffness assembly.
if a.manufactured_strain is None:
    xmin,xmax=xyz[:,0].min(),xyz[:,0].max()
    fixed_nodes=np.flatnonzero(np.isclose(xyz[:,0],xmin,atol=1e-6))
    load_nodes=np.flatnonzero(np.isclose(xyz[:,0],xmax,atol=1e-6))
    if len(fixed_nodes)<3 or len(load_nodes)<3:raise RuntimeError('Insufficient nodes on boundary planes')
    fixed=(fixed_nodes[:,None]*3+np.arange(3)).ravel();free=np.setdiff1d(np.arange(3*N),fixed)
    F=np.zeros(3*N);loaded_area=None
    if a.load_mode=='equal_nodal':F[3*load_nodes+2]=-a.force_n/len(load_nodes)
    else:
        from collections import Counter
        face_counts=Counter(tuple(sorted(int(tet[i]) for i in face)) for tet in tets for face in ((0,1,2),(0,1,3),(0,2,3),(1,2,3)))
        weights=np.zeros(N);loaded_area=0.0
        for face,count in face_counts.items():
            if count==1 and all(np.isclose(xyz[i,0],xmax,rtol=0,atol=1e-6) for i in face):
                pt=xyz[list(face)];area=float(np.linalg.norm(np.cross(pt[1]-pt[0],pt[2]-pt[0]))/2)
                if area<=0:raise ValueError('degenerate traction face')
                weights[list(face)]+=area/3;loaded_area+=area
        if loaded_area<=0:raise RuntimeError('no surface triangles on x_max')
        F[2::3]=-a.force_n*weights/loaded_area
        load_nodes=np.flatnonzero(weights>0)
    u=np.zeros(3*N);u[free]=spsolve(K[free,:][:,free],F[free])
else:
    lower=xyz.min(axis=0); upper=xyz.max(axis=0)
    fixed_nodes=np.flatnonzero(np.any(np.isclose(xyz,lower,rtol=0,atol=1e-7)|np.isclose(xyz,upper,rtol=0,atol=1e-7),axis=1))
    fixed=(fixed_nodes[:,None]*3+np.arange(3)).ravel();free=np.setdiff1d(np.arange(3*N),fixed)
    if not len(free):raise RuntimeError('Manufactured test requires interior DOFs')
    exact=a.manufactured_strain*xyz*np.array([1,-nu,-nu]); F=np.zeros(3*N);u=np.zeros(3*N);u[fixed]=exact.ravel()[fixed]
    u[free]=spsolve(K[free,:][:,free],-K[free,:][:,fixed]@u[fixed]);load_nodes=np.array([],dtype=int)
if not np.isfinite(u).all():raise RuntimeError('FEM solution contains nonfinite values')
reactions=K@u-F
stress=[]
for tet,B in zip(tets,Bcache):
    eps=B@u[(tet[:,None]*3+np.arange(3)).ravel()]
    sx,sy,sz,txy,tyz,txz=D@eps
    vm=math.sqrt(0.5*((sx-sy)**2+(sy-sz)**2+(sz-sx)**2)+3*(txy*txy+tyz*tyz+txz*txz))
    stress.append(vm)
stress=np.asarray(stress)
reaction_sum=reactions[fixed_nodes[:,None]*3+np.arange(3)].sum(axis=0)
force_sum=F.reshape(-1,3).sum(axis=0)
result={'schema':'structural-fem3d-v1','solver':'custom SciPy linear tetrahedral FEM (not Code_Aster)',
 'mesh':str(mesh),'units':{'length':'mm','force':'N','stress':'MPa'},
 'input':{'young_mpa':E,'poisson':nu,'force_n':a.force_n,'fixed_plane':'x_min','load_plane':'x_max','load_direction':'-Z','load_mode':a.load_mode},
 'nodes':N,'tetrahedra':len(tets),'fixed_nodes':len(fixed_nodes),'load_nodes':len(load_nodes),
 'max_displacement_mm':float(np.linalg.norm(u.reshape(-1,3),axis=1).max()),
 'max_von_mises_mpa':float(stress.max()),'reaction_n':reaction_sum.tolist(),
 'force_balance_residual_n':float(np.linalg.norm(reaction_sum+force_sum)),
 'min_tet_volume_mm3':float(min(volumes)),
 'boundary_evidence':{'fixed_node_tags':[int(tags[i]) for i in fixed_nodes], 'loaded_node_tags':[int(tags[i]) for i in load_nodes],
 'load_representation':'equal nodal forces -Z on x_max' if a.load_mode=='equal_nodal' else 'uniform traction integrated over boundary triangles on x_max',
 'load_mode':a.load_mode,'loaded_area_mm2':loaded_area if a.manufactured_strain is None else None,
 'applied_resultant_n':force_sum.tolist(),
 'applied_moment_about_origin_nmm':np.cross(xyz,F.reshape(-1,3)).sum(axis=0).tolist(),
 'element':'4-node linear tetrahedron, small-strain isotropic elasticity'},
 'limitations':'Linear elastic 4-node tetrahedra; nodal load approximation; no mesh convergence or experimental validation. Not suitable for approval.'}
if a.manufactured_strain is not None:
    expected_stress=E*a.manufactured_strain
    result['input']={'young_mpa':E,'poisson':nu,'manufactured_strain':a.manufactured_strain,'boundary':'exact affine displacement on all exterior faces'}
    result['benchmark']={'kind':'3d_affine_uniaxial_patch','expected_von_mises_mpa':expected_stress,
        'max_displacement_error_mm':float(np.max(np.abs(u.reshape(-1,3)-exact))),
        'max_von_mises_error_mpa':float(np.max(np.abs(stress-expected_stress))),
        'interior_dofs':len(free),'physical_validation':'not_performed'}
    result['boundary_evidence']['load_representation']='prescribed affine displacement on exterior; zero body force'
    result['limitations']='Manufactured affine patch tests the tet4 stiffness/solution on this boundary; it does not verify the legacy cantilever load case or physical behavior.'
(out/'summary.json').write_text(json.dumps(result,indent=2))
# Nodal displacement and cell von Mises in CSV for downstream postprocessing.
with (out/'displacement.csv').open('w') as f:
    f.write('node_id,x_mm,y_mm,z_mm,ux_mm,uy_mm,uz_mm\n')
    for i,(x,d) in enumerate(zip(xyz,u.reshape(-1,3))):f.write(f'{i},{x[0]},{x[1]},{x[2]},{d[0]},{d[1]},{d[2]}\n')
with (out/'stress.csv').open('w') as f:
    f.write('element_id,von_mises_mpa\n')
    for i,v in enumerate(stress):f.write(f'{i},{v}\n')
print(json.dumps(result,indent=2))
