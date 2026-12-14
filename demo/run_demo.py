#!/usr/bin/env python3
"""Reproducible, real numerical proof-of-concept; not a 6-solver validation."""
import json, math, subprocess, sys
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
L,H,t=0.10,0.020,0.004
E,nu=2.0e9,0.35
F=-10.0 # N, downward load on right edge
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
rng=np.random.default_rng(2027); samples=10000
loads=rng.normal(10,1,samples); thicknesses=rng.normal(t,0.0002,samples)
# bending stress at root for rectangular section: sigma=6FL/(t H^2) (thickness t is width)
sigma=np.abs(6*loads*L/(thicknesses*H**2));limit=5e6
result={'kind':'technical_demo','solvers':{'geometry_mesh':'Gmsh','structural':'custom Python SciPy 2D linear plane-stress FEM','uncertainty':'NumPy Monte Carlo','plots':'Matplotlib'},'not_connected':['OpenFOAM','MBDyn','Code_Aster','OpenRadioss','OpenTURNS','ParaView','NVIDIA NIM'], 'input':{'length_m':L,'height_m':H,'thickness_m':t,'E_Pa':E,'nu':nu,'load_N':F},'mesh':{'nodes':n,'triangles':len(tris)},'fem':{'max_displacement_m':float(np.linalg.norm(disp,axis=1).max()),'max_von_mises_Pa':float(vm.max())},'uncertainty':{'samples':samples,'analytical_bending_stress_mean_Pa':float(sigma.mean()),'probability_exceeding_5MPa':float(np.mean(sigma>limit))}}
(OUT/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
fig,ax=plt.subplots(1,2,figsize=(11,4));im=ax[0].tripcolor(xy[:,0]*1000,xy[:,1]*1000,tris,facecolors=vm/1e6,edgecolors='none',cmap='viridis');fig.colorbar(im,ax=ax[0],label='Von Mises (MPa)');ax[0].set_title('FEM stress, sample cantilever');ax[0].set_xlabel('x (mm)');ax[0].set_ylabel('y (mm)');ax[0].set_aspect('equal');ax[1].hist(sigma/1e6,bins=45);ax[1].axvline(limit/1e6,color='red',linestyle='--',label='Illustrative limit');ax[1].set_title('Analytical beam stress uncertainty');ax[1].set_xlabel('Stress (MPa)');ax[1].legend();fig.tight_layout();fig.savefig(OUT/'report.png',dpi=160);plt.close(fig)
(OUT/'README.txt').write_text('DEMO ONLY: Gmsh mesh + custom SciPy FEM + NumPy uncertainty. No OpenFOAM, MBDyn, Code_Aster, OpenRadioss, OpenTURNS, ParaView or NVIDIA simulation was executed. Do not use for design approval.\n')
print(json.dumps(result,indent=2))
