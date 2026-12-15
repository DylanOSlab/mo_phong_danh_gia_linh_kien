"""Bounded manufactured affine 3D patch test against analytical elasticity."""
import hashlib,importlib.metadata,json,math,os,re,shutil,subprocess,sys,uuid
from pathlib import Path
from .chain import digest,write
ROOT=Path(__file__).resolve().parents[1]

def run(protocol_file,output):
    import gmsh
    p=json.loads(Path(protocol_file).read_text())
    # Protocol limits are validated before any mesh or solver is run.
    if p.get('benchmark')!='3d_affine_uniaxial_patch' or p.get('box_mm')!=[20,10,10] or p.get('mesh_mm')!=[5,3] or p.get('young_mpa')!=2000 or p.get('poisson')!=.3 or p.get('strain')!=.001 or p.get('max_displacement_error_mm')!=1e-9 or p.get('max_stress_error_mpa')!=1e-7 or p.get('max_seconds_per_run')!=180:raise ValueError('unsupported benchmark protocol')
    root=Path(output).resolve()/uuid.uuid4().hex;root.mkdir(parents=True);write(root/'protocol.json',p);(root/'source').mkdir();shutil.copy2(ROOT/'structural/run_fem3d.py',root/'source/run_fem3d.py');rows=[]
    try:
        for h in p['mesh_mm']:
            out=root/('mesh_'+str(h));out.mkdir();gmsh.initialize()
            try:
                gmsh.option.setNumber('General.Terminal',0);gmsh.model.add('affine_box');gmsh.model.occ.addBox(0,0,0,*p['box_mm']);gmsh.model.occ.synchronize();gmsh.option.setNumber('Mesh.MeshSizeMin',h);gmsh.option.setNumber('Mesh.MeshSizeMax',h);gmsh.model.mesh.generate(3);gmsh.write(str(out/'mesh.msh'))
            finally:gmsh.finalize()
            cmd=[sys.executable,str(ROOT/'structural/run_fem3d.py'),'--mesh',str(out/'mesh.msh'),'--out',str(out/'solver'),'--young-mpa',str(p['young_mpa']),'--poisson',str(p['poisson']),'--manufactured-strain',str(p['strain'])]
            proc=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True,timeout=180,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'});(out/'solver.log').write_text(proc.stdout+'\n'+proc.stderr)
            if proc.returncode:raise RuntimeError('benchmark solver failed')
            data=json.loads((out/'solver/summary.json').read_text());b=data['benchmark'];rows.append({'mesh_mm':h,'nodes':data['nodes'],'tetrahedra':data['tetrahedra'],**b})
        passed=all(x['max_displacement_error_mm']<=p['max_displacement_error_mm'] and x['max_von_mises_error_mpa']<=p['max_stress_error_mpa'] and x['interior_dofs']>0 for x in rows)
        revision=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,text=True,capture_output=True).stdout.strip();dirty=bool(subprocess.run(['git','status','--porcelain'],cwd=ROOT,text=True,capture_output=True).stdout.strip())
        result={'schema':'ives-affine-benchmark-v1','run_id':root.name,'source_revision':revision,'working_tree_dirty':dirty,'solver_source_sha256':digest(root/'source/run_fem3d.py'),'versions':{n:importlib.metadata.version(n) for n in ('gmsh','numpy','scipy')},'results':rows,'numerical_decision':'VERIFIED_FOR_AFFINE_PATCH_ONLY' if passed else 'INDETERMINATE','engineering_acceptance':'NOT_ASSESSED','physical_validation':'NOT_PERFORMED','scope':p['scope']}
        write(root/'results.json',result);write(root/'manifest.json',{'schema':'ives-affine-benchmark-evidence-v1','run_id':root.name,'artifacts':{str(x.relative_to(root)):digest(x) for x in root.rglob('*') if x.is_file() and x!=root/'manifest.json'}})
        verify(root);return root
    except Exception as exc:write(root/'failure.json',{'state':'BLOCKED','error':str(exc)});raise

def verify(folder,expected_manifest=None):
    root=Path(folder).resolve(strict=True);m=json.loads((root/'manifest.json').read_text());items=m.get('artifacts',{})
    required={'protocol.json','results.json','source/run_fem3d.py'}|{f'mesh_{h}/{n}' for h in (5,3) for n in ('mesh.msh','solver/summary.json','solver/displacement.csv','solver/stress.csv','solver.log')}
    if m.get('schema')!='ives-affine-benchmark-evidence-v1' or not required.issubset(items):raise ValueError('benchmark artifacts missing')
    if expected_manifest and digest(root/'manifest.json')!=expected_manifest:raise ValueError('manifest mismatch')
    for name,h in items.items():
        path=(root/name).resolve()
        if not path.is_relative_to(root) or not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h) or not path.is_file() or digest(path)!=h:raise ValueError('benchmark artifact mismatch '+name)
    p=json.loads((root/'protocol.json').read_text());result=json.loads((root/'results.json').read_text())
    if p.get('benchmark')!='3d_affine_uniaxial_patch' or p.get('box_mm')!=[20,10,10] or p.get('mesh_mm')!=[5,3] or p.get('young_mpa')!=2000 or p.get('poisson')!=.3 or p.get('strain')!=.001 or p.get('max_displacement_error_mm')!=1e-9 or p.get('max_stress_error_mpa')!=1e-7:raise ValueError('benchmark protocol mismatch')
    if result['run_id']!=m['run_id'] or len(result['results'])!=2 or result.get('solver_source_sha256')!=digest(root/'source/run_fem3d.py'):raise ValueError('benchmark identity mismatch')
    for row,h in zip(result['results'],(5,3)):
        child=json.loads((root/f'mesh_{h}/solver/summary.json').read_text())
        if row['mesh_mm']!=h or any(row[k]!=v for k,v in child['benchmark'].items()):raise ValueError('benchmark result mismatch')
        import csv, numpy as np, gmsh
        gmsh.initialize()
        try:
            gmsh.option.setNumber('General.Terminal',0);gmsh.open(str(root/f'mesh_{h}/mesh.msh'));tags,xyz,_=gmsh.model.mesh.getNodes();xyz=np.asarray(xyz).reshape(-1,3)
            types,_,conns=gmsh.model.mesh.getElements(3);ntet=sum(len(conn)//4 for typ,conn in zip(types,conns) if int(typ)==4)
        finally:gmsh.finalize()
        with (root/f'mesh_{h}/solver/displacement.csv').open(newline='') as f:nodes=list(csv.DictReader(f))
        with (root/f'mesh_{h}/solver/stress.csv').open(newline='') as f:cells=list(csv.DictReader(f))
        if len(nodes)!=len(tags) or len(cells)!=ntet or row['nodes']!=len(tags) or row['tetrahedra']!=ntet:raise ValueError('benchmark mesh/field count mismatch')
        if not np.allclose(xyz.min(axis=0),[0,0,0],rtol=0,atol=1e-7) or not np.allclose(xyz.max(axis=0),p['box_mm'],rtol=0,atol=1e-7):raise ValueError('benchmark geometry mismatch')
        boundary=np.any(np.isclose(xyz,xyz.min(axis=0),rtol=0,atol=1e-7)|np.isclose(xyz,xyz.max(axis=0),rtol=0,atol=1e-7),axis=1)
        if row['interior_dofs']!=3*int(np.count_nonzero(~boundary)) or child['input']['manufactured_strain']!=p['strain'] or child['input']['young_mpa']!=p['young_mpa'] or child['input']['poisson']!=p['poisson'] or row['expected_von_mises_mpa']!=p['young_mpa']*p['strain']:raise ValueError('benchmark scope mismatch')
        coords=np.array([[float(x[k]) for k in ('x_mm','y_mm','z_mm')] for x in nodes]);u=np.array([[float(x[k]) for k in ('ux_mm','uy_mm','uz_mm')] for x in nodes]);stress=np.array([float(x['von_mises_mpa']) for x in cells])
        if not np.allclose(coords,xyz,rtol=0,atol=1e-9) or not np.isfinite(u).all() or not np.isfinite(stress).all():raise ValueError('benchmark mesh/field mismatch')
        exact=p['strain']*xyz*np.array([1,-p['poisson'],-p['poisson']]);du=float(np.max(np.abs(u-exact)));ds=float(np.max(np.abs(stress-p['young_mpa']*p['strain'])))
        if not math.isclose(du,row['max_displacement_error_mm'],rel_tol=1e-6,abs_tol=1e-15) or not math.isclose(ds,row['max_von_mises_error_mpa'],rel_tol=1e-6,abs_tol=1e-12):raise ValueError('benchmark field metrics mismatch')
    passed=all(x['max_displacement_error_mm']<=p['max_displacement_error_mm'] and x['max_von_mises_error_mpa']<=p['max_stress_error_mpa'] and x['interior_dofs']>0 for x in result['results'])
    if result['numerical_decision']!=('VERIFIED_FOR_AFFINE_PATCH_ONLY' if passed else 'INDETERMINATE'):raise ValueError('benchmark decision mismatch')
    return {'integrity':'verified','run_id':m['run_id'],'decision':result['numerical_decision']}
