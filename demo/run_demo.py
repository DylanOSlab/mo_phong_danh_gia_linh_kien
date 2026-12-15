#!/usr/bin/env python3
"""Reproducible, real numerical proof-of-concept; not a 6-solver validation."""
import json, math, subprocess, sys, argparse, os, datetime
from pathlib import Path
import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'demo_results'; OUT.mkdir(exist_ok=True)
# 2D plane-stress cantilever in SI units, generated and meshed by Gmsh.
parser=argparse.ArgumentParser(description='Parameterized cantilever FEM demonstration')
parser.add_argument('--output', default=str(OUT))
parser.add_argument('--seed', type=int, default=2027)
parser.add_argument('--load-cov', type=float, default=0.1)
parser.add_argument('--thickness-cov', type=float, default=0.05)
parser.add_argument('--length-mm',type=float,default=100)
parser.add_argument('--height-mm',type=float,default=20)
parser.add_argument('--thickness-mm',type=float,default=4)
parser.add_argument('--young-mpa',type=float,default=2000)
parser.add_argument('--poisson',type=float,default=0.35)
parser.add_argument('--force-n',type=float,default=10)
parser.add_argument('--limit-mpa',type=float,default=5)
args=parser.parse_args()
OUT=Path(args.output).resolve(); OUT.mkdir(parents=True, exist_ok=True)
if not (0 <= args.seed <= 2**32-1 and 0 <= args.load_cov <= 0.25 and 0 <= args.thickness_cov <= 0.1): parser.error("invalid seed or uncertainty coefficients")
for key,low,high in [('length_mm',20,300),('height_mm',5,80),('thickness_mm',1,30),('young_mpa',100,200000),('force_n',0.1,1000),('limit_mpa',0.1,1000)]:
    val=getattr(args,key)
    if not math.isfinite(val) or not low<=val<=high: parser.error(f'{key} must be between {low} and {high}')
if not 0<=args.poisson<0.49: parser.error('poisson must be in [0, 0.49)')
L,H,t=args.length_mm/1000,args.height_mm/1000,args.thickness_mm/1000
E,nu=args.young_mpa*1e6,args.poisson
F=-args.force_n
limit=args.limit_mpa*1e6
geo=f'''SetFactory("Built-in");
Point(1)={{0,0,0,0.004}}; Point(2)={{{L},0,0,0.004}};
Point(3)={{{L},{H},0,0.004}}; Point(4)={{0,{H},0,0.004}};
Line(1)={{1,2}}; Line(2)={{2,3}}; Line(3)={{3,4}}; Line(4)={{4,1}};
Curve Loop(1)={{1,2,3,4}}; Plane Surface(1)={{1}};
Mesh.Algorithm=6; Mesh.MshFileVersion=2.2;
'''
(OUT/'cantilever.geo').write_text(geo)
subprocess.run(['gmsh',str(OUT/'cantilever.geo'),'-2','-format','msh2','-o',str(OUT/'cantilever.msh'),'-v','1'],check=True)
# Parse Gmsh v2 ASCII: triangular linear elements only.
lines=(OUT/'cantilever.msh').read_text().splitlines()
def block(key):
    a=lines.index('$'+key)+1; n=int(lines[a]); return lines[a+1:a+1+n]
node_rows=block('Nodes'); ids=[int(x.split()[0]) for x in node_rows]; xy=np.array([[float(v) for v in x.split()[1:3]] for x in node_rows]); idmap={n:i for i,n in enumerate(ids)}
tris=[]
for row in block('Elements'):
    v=list(map(int,row.split())); kind=v[1]; tags=v[2];
    if kind==2: tris.append([idmap[n] for n in v[3+tags:6+tags]])
if not tris: raise RuntimeError('Gmsh did not produce triangles')
tris=np.array(tris); n=len(xy); K=lil_matrix((2*n,2*n)); D=E/(1-nu**2)*np.array([[1,nu,0],[nu,1,0],[0,0,(1-nu)/2]])
for tri in tris:
    x=xy[tri,0];y=xy[tri,1]; area=abs(np.linalg.det(np.array([[1,x[0],y[0]],[1,x[1],y[1]],[1,x[2],y[2]]])))/2
    if area<1e-12: raise ValueError('Degenerate element')
    b=np.array([y[1]-y[2],y[2]-y[0],y[0]-y[1]])/(2*area)
    c=np.array([x[2]-x[1],x[0]-x[2],x[1]-x[0]])/(2*area)
    B=np.zeros((3,6))
    for k in range(3): B[0,2*k]=b[k];B[1,2*k+1]=c[k];B[2,2*k]=c[k];B[2,2*k+1]=b[k]
    ke=t*area*(B.T@D@B)
    dof=np.array([[2*i,2*i+1] for i in tri]).flatten()
    for a in range(6):
        for z in range(6):K[dof[a],dof[z]]+=ke[a,z]
force=np.zeros(2*n); right=np.flatnonzero(np.isclose(xy[:,0],L,atol=1e-8)); left=np.flatnonzero(np.isclose(xy[:,0],0,atol=1e-8))
# Uniform resultant force distributed to right-edge nodes.
force[2*right+1]=F/len(right)
fixed=np.array([[2*i,2*i+1] for i in left]).flatten(); free=np.setdiff1d(np.arange(2*n),fixed)
u=np.zeros(2*n);u[free]=spsolve(K.tocsr()[free,:][:,free],force[free]); disp=u.reshape(-1,2)
# Element von Mises stresses
vm=[]
for tri in tris:
    x=xy[tri,0];y=xy[tri,1];area=abs(np.linalg.det(np.array([[1,x[0],y[0]],[1,x[1],y[1]],[1,x[2],y[2]]])))/2
    b=np.array([y[1]-y[2],y[2]-y[0],y[0]-y[1]])/(2*area);c=np.array([x[2]-x[1],x[0]-x[2],x[1]-x[0]])/(2*area)
    B=np.zeros((3,6))
    for k in range(3):B[0,2*k]=b[k];B[1,2*k+1]=c[k];B[2,2*k]=c[k];B[2,2*k+1]=b[k]
    sig=D@(B@disp[tri].flatten());vm.append(math.sqrt(sig[0]**2-sig[0]*sig[1]+sig[1]**2+3*sig[2]**2))
vm=np.array(vm)
# Actual uncertainty propagation for beam analytical stress (separate from FEM), not OpenTURNS.
rng=np.random.default_rng(args.seed); samples=10000
loads=rng.normal(abs(F),args.load_cov*abs(F),samples); thicknesses=rng.normal(t,args.thickness_cov*t,samples)
# bending stress at root for rectangular section: sigma=6FL/(t H^2) (thickness t is width)
sigma=np.abs(6*loads*L/(thicknesses*H**2))
result={'kind':'technical_demo','solvers':{'geometry_mesh':'Gmsh','structural':'custom Python SciPy 2D linear plane-stress FEM','uncertainty':'NumPy Monte Carlo','plots':'Matplotlib'},'not_connected':['OpenFOAM','MBDyn','Code_Aster','OpenRadioss','OpenTURNS','ParaView','NVIDIA NIM'], 'input':{'length_m':L,'height_m':H,'thickness_m':t,'E_Pa':E,'nu':nu,'load_N':F,'limit_MPa':args.limit_mpa},'mesh':{'nodes':n,'triangles':len(tris)},'fem':{'max_displacement_m':float(np.linalg.norm(disp,axis=1).max()),'max_von_mises_Pa':float(vm.max())},'uncertainty':{'samples':samples,'seed':args.seed,'load_cov':args.load_cov,'thickness_cov':args.thickness_cov,'analytical_bending_stress_mean_Pa':float(sigma.mean()),'probability_exceeding_limit':float(np.mean(sigma>limit)),'probability_exceeding_5MPa':float(np.mean(sigma>limit)) if args.limit_mpa==5 else None}}
# Transparent validation metrics: no assertion of engineering approval.
result['quality']={'mesh_generated':bool(n>0 and len(tris)>0),
    'fem_finite':bool(np.all(np.isfinite(u)) and np.all(np.isfinite(vm))),
    'max_displacement_to_length':float(np.linalg.norm(disp,axis=1).max()/L),
    'load_reaction_residual_N':float(abs((K.tocsr()@u-force)[2*left+1].sum()+F)),
    'note':'Numerical sanity checks only; no mesh convergence study or experimental validation'}
result['workflow']={'mode':'verified_partial_demo','stages':[
 {'id':'geometry','tool':'Gmsh','status':'completed','artifact':'cantilever.geo'},
 {'id':'meshing','tool':'Gmsh','status':'completed','artifact':'cantilever.msh'},
 {'id':'structural','tool':'SciPy FEM','status':'completed','artifact':'results.json'},
 {'id':'uncertainty','tool':'NumPy Monte Carlo','status':'completed','artifact':'results.json'},
 {'id':'report','tool':'Matplotlib','status':'completed','artifact':'report.png'},
 {'id':'injection_molding','tool':'OpenFOAM','status':'not_integrated'},
 {'id':'multibody','tool':'MBDyn','status':'not_integrated'},
 {'id':'advanced_structural','tool':'Code_Aster/OpenRadioss','status':'not_integrated'},
 {'id':'uq_solver','tool':'OpenTURNS','status':'not_integrated'},
 {'id':'postprocessing','tool':'ParaView','status':'not_integrated'}]}
(OUT/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
fig,ax=plt.subplots(1,2,figsize=(11,4));im=ax[0].tripcolor(xy[:,0]*1000,xy[:,1]*1000,tris,facecolors=vm/1e6,edgecolors='none',cmap='viridis');fig.colorbar(im,ax=ax[0],label='Von Mises (MPa)');ax[0].set_title('FEM stress, sample cantilever');ax[0].set_xlabel('x (mm)');ax[0].set_ylabel('y (mm)');ax[0].set_aspect('equal');ax[1].hist(sigma/1e6,bins=45);ax[1].axvline(limit/1e6,color='red',linestyle='--',label=f'Illustrative limit ({args.limit_mpa:g} MPa)');ax[1].set_title('Analytical beam stress uncertainty');ax[1].set_xlabel('Stress (MPa)');ax[1].legend();fig.tight_layout();fig.savefig(OUT/'report.png',dpi=160);plt.close(fig)
(OUT/'README.txt').write_text('DEMO ONLY: Gmsh mesh + custom SciPy FEM + NumPy uncertainty. No OpenFOAM, MBDyn, Code_Aster, OpenRadioss, OpenTURNS, ParaView or NVIDIA simulation was executed. Do not use for design approval.\n')
# Stage manifest: machine-readable contract for future solver adapters.
(OUT/'manifest.json').write_text(json.dumps({'schema':'simulation-manifest-v1',
 'run_id':os.environ.get('GITHUB_RUN_ID','local'),
 'generated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'units':{'length':'m','force':'N','stress':'Pa','displacement':'m'},
 'artifacts':['cantilever.geo','cantilever.msh','results.json','report.png'],
 'workflow':result['workflow'],'quality':result['quality']},indent=2))
print(json.dumps(result,indent=2))
