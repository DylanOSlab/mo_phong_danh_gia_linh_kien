"""Bounded P2 elasticity adapter: quadratic displacement on linear geometry."""
import argparse,json,math,resource,time
from pathlib import Path
import gmsh
import numpy as np
import scipy,skfem
from scipy.sparse.linalg import LinearOperator,cg
from skfem import MeshTet,Basis,FacetBasis,ElementVector,ElementTetP2,asm,LinearForm,Functional,condense
from skfem.models.elasticity import linear_elasticity

@Functional
def area(w):return 1+0*w.x[0]
@Functional
def mean_z(w):return w.u[2]
@LinearForm
def force_z(v,w):return -v[2]

def run(meshfile,out,young,nu,force):
    started=time.monotonic()
    if not (math.isfinite(young) and 100<=young<=200000 and math.isfinite(nu) and 0<=nu<.49 and math.isfinite(force) and .1<=force<=1000):raise ValueError('invalid material/load')
    out=Path(out);out.mkdir(parents=True,exist_ok=False);gmsh.initialize()
    try:
        gmsh.option.setNumber('General.Terminal',0);gmsh.open(str(meshfile));tags,coords,_=gmsh.model.mesh.getNodes();xyz=np.asarray(coords,dtype=float).reshape(-1,3);index={int(v):i for i,v in enumerate(tags)};types,_,conns=gmsh.model.mesh.getElements(3)
        parts=[np.array([[index[int(v)] for v in row] for row in np.asarray(c,dtype=int).reshape(-1,4)]) for t,c in zip(types,conns) if int(t)==4]
    finally:gmsh.finalize()
    if not parts:raise ValueError('mesh has no linear tetrahedra')
    tets=np.vstack(parts)
    if not 0<len(tets)<=10000:raise ValueError('P2 adapter permits at most 10000 tetrahedra')
    mesh=MeshTet(xyz.T,tets.T);xmin=float(xyz[:,0].min());xmax=float(xyz[:,0].max());left=mesh.facets_satisfying(lambda x:np.isclose(x[0],xmin,rtol=0,atol=1e-6),boundaries_only=True);right=mesh.facets_satisfying(lambda x:np.isclose(x[0],xmax,rtol=0,atol=1e-6),boundaries_only=True)
    if not len(left) or not len(right):raise ValueError('boundary faces missing')
    el=ElementVector(ElementTetP2());basis=Basis(mesh,el,intorder=4);fb=FacetBasis(mesh,el,facets=right,intorder=4);surface=float(asm(area,fb))
    if basis.N>50000 or surface<=0:raise ValueError('P2 adapter permits at most 50000 DOFs')
    lam=young*nu/((1+nu)*(1-2*nu));mu=young/(2*(1+nu));A=asm(linear_elasticity(lam,mu),basis);rhs=asm(force_z,fb)*(force/surface);fixed=basis.get_dofs(facets=left);K,b,u,free=condense(A,rhs,D=fixed);diag=K.diagonal()
    if np.any(diag<=0):raise ValueError('non-positive stiffness diagonal')
    iterations=[0]
    def count(_):iterations[0]+=1
    sol,info=cg(K,b,M=LinearOperator(K.shape,matvec=lambda v:v/diag,dtype=float),rtol=1e-10,atol=1e-12,maxiter=12000,callback=count)
    if info!=0:raise RuntimeError('P2 CG did not converge: '+str(info))
    u[free]=sol;residual=float(np.linalg.norm(K@sol-b)/max(np.linalg.norm(b),1e-30))
    if not np.isfinite(u).all() or residual>1e-8:raise ValueError('invalid solution residual')
    split=basis.split_indices();expected=np.arange(basis.N//3)*3
    if basis.N%3 or any(not np.array_equal(v,expected+i) for i,v in enumerate(split)):raise ValueError('unexpected vector DOF ordering')
    points=basis.doflocs[:,split[0]].T;vectors=u.reshape(-1,3);connect=(basis.element_dofs[0::3,:].T//3).astype(int);edges=((0,1),(1,2),(0,2),(0,3),(1,3),(2,3))
    if connect.shape!=(len(tets),10):raise ValueError('unexpected quadratic element layout')
    for j,(a,b_) in enumerate(edges):
        if not np.allclose(points[connect[:,4+j]],(points[connect[:,a]]+points[connect[:,b_]])/2,rtol=0,atol=1e-8):raise ValueError('quadratic edge ordering mismatch')
    grad=basis.interpolate(u).grad;strain=(grad+np.swapaxes(grad,0,1))/2;trace=np.trace(strain,axis1=0,axis2=1);stress=2*mu*strain
    for axis in range(3):stress[axis,axis]+=lam*trace
    sx,sy,sz=stress[0,0],stress[1,1],stress[2,2];vm=np.sqrt(.5*((sx-sy)**2+(sy-sz)**2+(sz-sx)**2)+3*(stress[0,1]**2+stress[1,2]**2+stress[0,2]**2));cell_mean=np.sum(vm*basis.dx,axis=1)/np.sum(basis.dx,axis=1)
    if not np.isfinite(cell_mean).all():raise ValueError('nonfinite stress field')
    with (out/'fields_p2.vtk').open('w',encoding='ascii') as f:
        f.write('# vtk DataFile Version 3.0\nIVES P2 displacement mm, element average von Mises MPa\nASCII\nDATASET UNSTRUCTURED_GRID\n');f.write(f'POINTS {len(points)} double\n')
        for x in points:f.write(' '.join(map(str,x))+'\n')
        f.write(f'CELLS {len(connect)} {len(connect)*11}\n')
        for t in connect:f.write('10 '+' '.join(map(str,t))+'\n')
        f.write(f'CELL_TYPES {len(connect)}\n'+'24\n'*len(connect));f.write(f'POINT_DATA {len(points)}\nVECTORS displacement_mm double\n')
        for v in vectors:f.write(' '.join(map(str,v))+'\n')
        f.write(f'CELL_DATA {len(connect)}\nSCALARS cell_mean_von_mises_MPa double 1\nLOOKUP_TABLE default\n')
        for v in cell_mean:f.write(str(float(v))+'\n')
    forces=rhs.reshape(-1,3);total=forces.sum(axis=0);moment=np.cross(points,forces).sum(axis=0);reaction=(A@u-rhs).reshape(-1,3).sum(axis=0)
    result={'schema':'ives-skfem-p2-v1','solver':'scikit-fem','solver_version':skfem.__version__,'scipy_version':scipy.__version__,'order':2,'geometry':'linear-tet geometry; quadratic displacement basis','nodes':len(xyz),'tetrahedra':len(tets),'dofs':int(basis.N),'vtk_points':len(points),'vtk_cells':len(connect),'metric':'area_mean_uz_on_x_max_mm','mean_uz_mm':float(asm(mean_z,fb,u=fb.interpolate(u))/surface),'max_nodal_displacement_mm':float(np.linalg.norm(vectors,axis=1).max()),'max_cell_mean_von_mises_mpa':float(cell_mean.max()),'end_surface_area_mm2':surface,'applied_force_n':total.tolist(),'applied_moment_nmm':moment.tolist(),'reaction_balance_n':(reaction+total).tolist(),'linear_residual':residual,'cg_iterations':iterations[0],'wall_seconds':time.monotonic()-started,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'input':{'young_mpa':young,'poisson':nu,'force_n':force,'clamp':'x_min','traction':'uniform -Z on x_max'},'limitations':'Linear elastic small-strain model; quadratic displacement over linear-facet geometry; cell mean stress, not peak stress; no physical validation.'}
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--mesh',required=True);p.add_argument('--out',required=True);p.add_argument('--young',type=float,required=True);p.add_argument('--poisson',type=float,required=True);p.add_argument('--force',type=float,required=True);a=p.parse_args();print(json.dumps(run(a.mesh,a.out,a.young,a.poisson,a.force),indent=2))
if __name__=='__main__':main()
