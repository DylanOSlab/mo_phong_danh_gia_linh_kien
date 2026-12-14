#!/usr/bin/env python3
"""One-command integrated CAD STEP -> Gmsh -> FEM3D -> QA -> manifest.
Only claims the solvers actually executed. Does not run other physics solvers.
"""
import argparse, json, math, subprocess, sys, time
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--mesh-mm',type=float,default=5)
p.add_argument('--young-mpa',type=float,default=2000)
p.add_argument('--poisson',type=float,default=0.35)
p.add_argument('--force-n',type=float,default=10)
p.add_argument('--convergence',action='store_true')
a=p.parse_args()
root=Path(__file__).resolve().parent.parent
out=root/'pipeline_results';out.mkdir(exist_ok=True)
steps=[]
def run(label,command):
    start=time.monotonic()
    proc=subprocess.run([sys.executable,*command],cwd=root,text=True,capture_output=True)
    item={'name':label,'status':'completed' if proc.returncode==0 else 'failed','seconds':round(time.monotonic()-start,2),'command':command}
    steps.append(item)
    (out/(label+'.log')).write_text(proc.stdout+'\n'+proc.stderr)
    if proc.returncode: raise RuntimeError(label+' failed: '+proc.stderr[-1200:])

try:
    run('cad_mesh',['cad/run_cad_mesh.py','--mesh-mm',str(a.mesh_mm)])
    run('structural_fem3d',['structural/run_fem3d.py','--young-mpa',str(a.young_mpa),'--poisson',str(a.poisson),'--force-n',str(a.force_n)])
    cad=json.loads((root/'cad_results/summary.json').read_text())
    fem=json.loads((root/'structural_results/summary.json').read_text())
    checks={
      'cad_solid':cad['solid_count']>0,
      'mesh_has_tetrahedra':cad['tetrahedra']>0,
      'same_mesh_node_count':cad['nodes']==fem['nodes'],
      'same_mesh_tet_count':cad['tetrahedra']==fem['tetrahedra'],
      'finite_stress_displacement':all(math.isfinite(float(fem[k])) for k in ['max_von_mises_mpa','max_displacement_mm']),
      'force_balance_residual_below_1_percent':fem['force_balance_residual_n']<max(1e-6,0.01*a.force_n),
    }
    if not all(checks.values()): raise RuntimeError('Quality gate failed: '+str(checks))
    convergence=[]
    if a.convergence:
        # A basic displacement trend, not proof of convergence or stress singularity resolution.
        for h in [max(a.mesh_mm,5),max(3,a.mesh_mm*0.75)]:
            run('mesh_'+str(h).replace('.','_'),['cad/run_cad_mesh.py','--mesh-mm',str(h)])
            run('fem_'+str(h).replace('.','_'),['structural/run_fem3d.py','--young-mpa',str(a.young_mpa),'--poisson',str(a.poisson),'--force-n',str(a.force_n)])
            d=json.loads((root/'structural_results/summary.json').read_text())
            convergence.append({'mesh_mm':h,'nodes':d['nodes'],'max_displacement_mm':d['max_displacement_mm'],'max_von_mises_mpa':d['max_von_mises_mpa']})
        # Restore the baseline data so published files match headline result.
        run('restore_baseline_mesh',['cad/run_cad_mesh.py','--mesh-mm',str(a.mesh_mm)])
        run('restore_baseline_fem',['structural/run_fem3d.py','--young-mpa',str(a.young_mpa),'--poisson',str(a.poisson),'--force-n',str(a.force_n)])
    result={'schema':'integrated-pipeline-v1','status':'completed','run_id':__import__('os').environ.get('GITHUB_RUN_ID','local'),
      'input':vars(a),'cad':cad,'structural':fem,'checks':checks,'convergence':convergence,'steps':steps,
      'executed_tools':['Gmsh OpenCASCADE','Gmsh 3D','custom SciPy FEM 3D'],
      'not_integrated':['FreeCAD executable','OpenFOAM','MBDyn','Code_Aster','OpenRadioss','OpenTURNS','ParaView','NVIDIA NIM'],
      'limitations':'Demo only. No real injection molding, dynamic loads, nonlinear failure, uncertainty propagation or engineering certification.'}
except Exception as e:
    result={'schema':'integrated-pipeline-v1','status':'failed','error':str(e),'steps':steps}
    (out/'summary.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
    raise
(out/'summary.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
print(json.dumps({'status':result['status'],'checks':result['checks'],'stress_MPa':fem['max_von_mises_mpa']},indent=2))
