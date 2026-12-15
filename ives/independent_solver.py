"""Independent scikit-fem linear elasticity adapter for a Gmsh tetrahedral mesh."""
import argparse,json,math
from pathlib import Path
import gmsh
import numpy as np
import scipy
import skfem
from scipy.sparse.linalg import LinearOperator,cg
from skfem import MeshTet,Basis,FacetBasis,ElementVector,ElementTetP1,ElementTetP2,asm,LinearForm,Functional,condense
from skfem.models.elasticity import linear_elasticity

@Functional
def area(w): return 1+0*w.x[0]
@Functional
def z_displacement(w): return w.u[2]
@LinearForm
def unit_traction(v,w): return -v[2]

def solve(meshfile,order,young,nu,force):
    if order not in (1,2) or not (100<=young<=200000 and 0<=nu<.49 and .1<=force<=1000):raise ValueError('unsupported solver inputs')
    gmsh.initialize()
    try:
        gmsh.option.setNumber('General.Terminal',0);gmsh.open(str(meshfile));tags,coords,_=gmsh.model.mesh.getNodes();xyz=np.asarray(coords,dtype=float).reshape(-1,3);ids={int(t):i for i,t in enumerate(tags)};types,_,conns=gmsh.model.mesh.getElements(3)
        tets=np.vstack([np.array([[ids[int(v)] for v in row] for row in np.asarray(c,dtype=int).reshape(-1,4)]) for t,c in zip(types,conns) if int(t)==4])
    finally:gmsh.finalize()
    if not 0<len(tets)<=6000:raise ValueError('mesh outside reference adapter budget')
    mesh=MeshTet(xyz.T,tets.T);xmin=float(xyz[:,0].min());xmax=float(xyz[:,0].max());left=mesh.facets_satisfying(lambda x:np.isclose(x[0],xmin,rtol=0,atol=1e-6),boundaries_only=True);right=mesh.facets_satisfying(lambda x:np.isclose(x[0],xmax,rtol=0,atol=1e-6),boundaries_only=True)
    if not len(left) or not len(right):raise ValueError('missing boundary facets')
    el=ElementVector(ElementTetP1() if order==1 else ElementTetP2());basis=Basis(mesh,el);fb=FacetBasis(mesh,el,facets=right,intorder=4);surface=float(asm(area,fb))
    if basis.N>50000 or surface<=0:raise ValueError('reference adapter resource limit')
    lam=young*nu/((1+nu)*(1-2*nu));mu=young/(2*(1+nu));A=asm(linear_elasticity(lam,mu),basis);rhs=asm(unit_traction,fb)*(force/surface);fixed=basis.get_dofs(facets=left);K,b,x,free=condense(A,rhs,D=fixed)
    diag=K.diagonal()
    if np.any(diag<=0):raise ValueError('invalid stiffness diagonal')
    M=LinearOperator(K.shape,matvec=lambda v:v/diag,dtype=float);solution,info=cg(K,b,M=M,rtol=1e-10,atol=1e-12,maxiter=12000)
    if info!=0:raise RuntimeError('reference CG failed or did not converge: '+str(info))
    x[free]=solution;relative=float(np.linalg.norm(K@solution-b)/max(np.linalg.norm(b),1e-30))
    if not np.isfinite(x).all() or relative>1e-8:raise ValueError('invalid reference solution residual')
    avg=float(asm(z_displacement,fb,u=fb.interpolate(x))/surface);force_sum=float(rhs[basis.split_indices()[2]].sum())
    return {'schema':'ives-skfem-reference-v1','solver':'scikit-fem','solver_version':skfem.__version__,'scipy_version':scipy.__version__,'order':order,'geometry_nodes':len(xyz),'tetrahedra':len(tets),'dofs':int(basis.N),'end_surface_area_mm2':surface,'load_resultant_z_n':force_sum,'clamp':'x_min all displacement components','traction':'uniform -Z on x_max, triangular integration','young_mpa':young,'poisson':nu,'force_n':force,'metric':'area_mean_uz_on_x_max_mm','value_mm':avg,'relative_linear_residual':relative,'solver_tolerance':{'rtol':1e-10,'atol':1e-12,'max_iterations':12000},'physical_validation':'NOT_PERFORMED','limitation':'finite element numerical comparison; no material or physical validation'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--mesh',required=True);p.add_argument('--order',type=int,choices=(1,2),required=True);p.add_argument('--young',type=float,required=True);p.add_argument('--poisson',type=float,required=True);p.add_argument('--force',type=float,required=True);p.add_argument('--output',required=True);a=p.parse_args();Path(a.output).write_text(json.dumps(solve(a.mesh,a.order,a.young,a.poisson,a.force),indent=2)+'\n')
if __name__=='__main__':main()
