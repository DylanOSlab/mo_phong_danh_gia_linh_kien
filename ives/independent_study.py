"""Matched scikit-fem P1/P2 and V7 P1 benchmark for a STEP load case."""
import csv,hashlib,json,math,os,re,shutil,subprocess,sys,tempfile,uuid
from collections import Counter
from pathlib import Path
import numpy as np
from .chain import digest,input_file,execute,verify as verify_child,write
ROOT=Path(__file__).resolve().parents[1]

def end_average(mesh,displacement):
    import gmsh
    gmsh.initialize()
    try:
        gmsh.option.setNumber('General.Terminal',0);gmsh.open(str(mesh));tags,flat,_=gmsh.model.mesh.getNodes();xyz=np.asarray(flat,dtype=float).reshape(-1,3);ids={int(t):i for i,t in enumerate(tags)};types,_,conns=gmsh.model.mesh.getElements(3)
        tets=np.vstack([np.array([[ids[int(v)] for v in row] for row in np.asarray(c,dtype=int).reshape(-1,4)]) for t,c in zip(types,conns) if int(t)==4])
    finally:gmsh.finalize()
    with Path(displacement).open(newline='') as f: nodes=list(csv.DictReader(f))
    if len(nodes)!=len(xyz):raise ValueError('displacement field size mismatch')
    for i,row in enumerate(nodes):
        if int(row['node_id'])!=i or not np.allclose([float(row[k]) for k in ('x_mm','y_mm','z_mm')],xyz[i],rtol=0,atol=1e-9):raise ValueError('mesh/node ordering mismatch')
    z=np.array([float(n['uz_mm']) for n in nodes]);faces=Counter(tuple(sorted(int(t[i]) for i in f)) for t in tets for f in ((0,1,2),(0,1,3),(0,2,3),(1,2,3)));xmax=xyz[:,0].max();surface=0.;integral=0.
    for face,count in faces.items():
        if count==1 and all(np.isclose(xyz[i,0],xmax,atol=1e-6,rtol=0) for i in face):
            p=xyz[list(face)];a=float(np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0]))/2);surface+=a;integral+=a*float(z[list(face)].mean())
    if surface<=0:raise ValueError('missing traction surface')
    return {'area_mm2':surface,'mean_uz_mm':integral/surface}

def run(dossier,protocol,output):
    source=Path(dossier).resolve(strict=True);d=json.loads(source.read_text());p=json.loads(Path(protocol).read_text())
    if p.get('schema')!='ives-independent-protocol-v1' or p.get('mesh_mm')!=[5,3] or p.get('orders')!=[1,2] or p.get('metric')!='area_mean_uz_on_x_max_mm' or p.get('max_p1_agreement_mm')!=1e-6 or p.get('max_p2_relative_change')!=.05 or p.get('max_p1_p2_relative_gap')!=.05 or p.get('max_seconds_per_solver')!=180:raise ValueError('unsupported comparison protocol')
    if d['load'].get('distribution')!='uniform_surface' or (d['load'].get('plane'),d['load'].get('direction'),d['boundary'].get('fixed_plane'))!=('x_max','-Z','x_min'):raise ValueError('protocol load/constraint mismatch')
    geo=input_file(source.parent,d['geometry'],{'.step','.stp'});doc=input_file(source.parent,d['document'],{'.txt','.pdf'});physical=dict(d);physical.pop('mesh_mm',None);physical_id=hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':')).encode()+geo.read_bytes()+doc.read_bytes()).hexdigest()
    root=Path(output).resolve()/uuid.uuid4().hex;root.mkdir(parents=True);write(root/'protocol.json',p);(root/'source').mkdir();shutil.copy2(ROOT/'ives/independent_solver.py',root/'source/independent_solver.py');shutil.copy2(ROOT/'structural/run_fem3d.py',root/'source/run_fem3d.py');write(root/'physical_case.json',{'physical_id':physical_id,'dossier_without_mesh':physical,'geometry_sha256':digest(geo),'document_sha256':digest(doc)});rows=[]
    try:
        for i,h in enumerate(p['mesh_mm']):
            inp=root/'inputs'/str(i);inp.mkdir(parents=True);shutil.copy2(geo,inp/geo.name);shutil.copy2(doc,inp/doc.name);child=dict(d);child['mesh_mm']=h;write(inp/'dossier.json',child);production=execute(inp/'dossier.json',root/'production');verify_child(production)
            mesh=production/'cad/mesh3d.msh';avg=end_average(mesh,production/'fem/displacement.csv');reference=[]
            for order in p['orders']:
                out=root/f'skfem_{h}_p{order}.json';log=root/f'skfem_{h}_p{order}.log'
                command=[sys.executable,'-m','ives.independent_solver','--mesh',str(mesh),'--order',str(order),'--young',str(d['material']['young_mpa']),'--poisson',str(d['material']['poisson']),'--force',str(d['load']['force_n']),'--output',str(out)]
                process=subprocess.run(command,cwd=ROOT,text=True,capture_output=True,timeout=180,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'});log.write_text(process.stdout+'\n'+process.stderr)
                if process.returncode:raise RuntimeError(f'scikit-fem h={h} order={order} failed; see {log}')
                reference.append(json.loads(out.read_text()))
            rows.append({'mesh_mm':h,'production_run_id':production.name,'production_mean_uz_mm':avg['mean_uz_mm'],'surface_area_mm2':avg['area_mm2'],'reference_p1_mm':reference[0]['value_mm'],'reference_p2_mm':reference[1]['value_mm'],'p1_agreement_mm':abs(avg['mean_uz_mm']-reference[0]['value_mm'])})
        p2change=abs(rows[1]['reference_p2_mm']-rows[0]['reference_p2_mm'])/abs(rows[1]['reference_p2_mm']);gap=abs(rows[1]['production_mean_uz_mm']-rows[1]['reference_p2_mm'])/abs(rows[1]['reference_p2_mm']);passed=all(r['p1_agreement_mm']<=p['max_p1_agreement_mm'] for r in rows) and p2change<=p['max_p2_relative_change'] and gap<=p['max_p1_p2_relative_gap']
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,ax=plt.subplots();hs=[x['mesh_mm'] for x in rows]
        ax.plot(hs,[x['production_mean_uz_mm'] for x in rows],'o-',label='IVES tet4')
        ax.plot(hs,[x['reference_p1_mm'] for x in rows],'x--',label='scikit-fem P1')
        ax.plot(hs,[x['reference_p2_mm'] for x in rows],'s-',label='scikit-fem P2')
        ax.set(xlabel='Target mesh size (mm)',ylabel='Mean x-max displacement z (mm)',title='Bracket: same mesh, uniform end traction');ax.legend();fig.tight_layout();fig.savefig(root/'comparison.png',dpi=140);plt.close(fig)
        text=(f"# So sánh bracket với solver độc lập\n\nMã trường hợp vật lý: {physical_id}. Cùng STEP, vật liệu, ngàm x_min và lực mặt -Z x_max. "
              f"Chuyển vị z trung bình theo diện tích mặt tải (mm): IVES P1 {rows[0]['production_mean_uz_mm']:.8g}/{rows[1]['production_mean_uz_mm']:.8g}; "
              f"scikit-fem P1 {rows[0]['reference_p1_mm']:.8g}/{rows[1]['reference_p1_mm']:.8g}; "
              f"scikit-fem P2 {rows[0]['reference_p2_mm']:.8g}/{rows[1]['reference_p2_mm']:.8g} tương ứng lưới 5/3 mm. "
              f"P2 thay đổi {p2change*100:.3g}% giữa hai lưới; chênh P1/P2 ở lưới 3 mm {gap*100:.3g}%. "
              f"Quyết định kiểm chứng số cho đại lượng này: {'đủ điều kiện theo protocol hạn chế' if passed else 'KHÔNG XÁC ĐỊNH'}. "
              "Hai lưới P2 chưa chứng minh hội tụ tổng quát. Chưa có xác nhận vật lý hay chấp nhận thiết kế.\n")
        (root/'report_vi.md').write_text(text,encoding='utf-8')
        write(root/'results.json',{'schema':'ives-independent-study-v1','study_id':root.name,'physical_id':physical_id,'rows':rows,'p2_relative_change':p2change,'p1_p2_relative_gap':gap,'numerical_verification':'SUPPORTED_METRIC_ONLY' if passed else 'INDETERMINATE','physical_validation':'NOT_PERFORMED','engineering_acceptance':'NOT_ASSESSED','scope':p['scope'],'source_revision':subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,text=True,capture_output=True).stdout.strip(),'working_tree_dirty':bool(subprocess.run(['git','status','--porcelain'],cwd=ROOT,text=True,capture_output=True).stdout.strip()),'solver_source_sha256':digest(root/'source/independent_solver.py'),'production_source_sha256':digest(root/'source/run_fem3d.py')})
        files={str(x.relative_to(root)):digest(x) for x in root.rglob('*') if x.is_file() and x!=root/'manifest.json'};write(root/'manifest.json',{'schema':'ives-independent-study-evidence-v1','study_id':root.name,'physical_id':physical_id,'artifacts':files});verify(root);return root
    except Exception as exc:write(root/'failure.json',{'state':'BLOCKED','error':str(exc),'completed_rows':rows});raise


def verify(folder,expected_manifest=None):
    root=Path(folder).resolve(strict=True);m=json.loads((root/'manifest.json').read_text());items=m.get('artifacts',{})
    required={'protocol.json','physical_case.json','results.json','report_vi.md','comparison.png','source/independent_solver.py','source/run_fem3d.py'}|{f'skfem_{h}_p{o}.{ext}' for h in (5,3) for o in (1,2) for ext in ('json','log')}
    if m.get('schema')!='ives-independent-study-evidence-v1' or not isinstance(items,dict) or not required.issubset(items):raise ValueError('independent study artifacts missing')
    if expected_manifest and digest(root/'manifest.json')!=expected_manifest:raise ValueError('manifest mismatch')
    for n,h in items.items():
        path=(root/n).resolve()
        if not path.is_relative_to(root) or not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h) or not path.is_file() or digest(path)!=h:raise ValueError('invalid independent artifact '+n)
    p=json.loads((root/'protocol.json').read_text());res=json.loads((root/'results.json').read_text());phys=json.loads((root/'physical_case.json').read_text())
    if p.get('mesh_mm')!=[5,3] or p.get('orders')!=[1,2] or p.get('metric')!='area_mean_uz_on_x_max_mm' or p.get('max_p1_agreement_mm')!=1e-6 or p.get('max_p2_relative_change')!=.05 or p.get('max_p1_p2_relative_gap')!=.05 or res['study_id']!=m['study_id'] or res['physical_id']!=m['physical_id'] or phys['physical_id']!=m['physical_id'] or len(res['rows'])!=2:raise ValueError('protocol or study identity mismatch')
    if res.get('solver_source_sha256')!=digest(root/'source/independent_solver.py') or res.get('production_source_sha256')!=digest(root/'source/run_fem3d.py'):raise ValueError('source digest mismatch')
    if digest(ROOT/'ives/independent_solver.py')!=res['solver_source_sha256'] or digest(ROOT/'structural/run_fem3d.py')!=res['production_source_sha256']:raise ValueError('installed solver differs from evidence; use matching source revision')
    rows=res['rows']
    for row,h in zip(rows,(5,3)):
        rid=row['production_run_id'];prefix='production/'+rid+'/'
        if not re.fullmatch('[0-9a-f]{32}',rid) or prefix+'manifest.json' not in items:raise ValueError('production artifact missing')
        child=root/'production'/rid;verify_child(child);normalized=json.loads((child/'normalized_case.json').read_text());d=normalized['dossier'];common=dict(d);common.pop('mesh_mm',None)
        if row['mesh_mm']!=h or d['mesh_mm']!=h or common!=phys['dossier_without_mesh'] or normalized['geometry_sha256']!=phys['geometry_sha256'] or normalized['document_sha256']!=phys['document_sha256']:raise ValueError('cross-case scope mismatch')
        raw_phys=hashlib.sha256(json.dumps(common,sort_keys=True,separators=(',',':')).encode()+(child/'inputs/geometry.step').read_bytes()+(child/normalized.get('document_artifact','inputs/technical.txt')).read_bytes()).hexdigest()
        if raw_phys!=m['physical_id']:raise ValueError('physical identity mismatch')
        avg=end_average(child/'cad/mesh3d.msh',child/'fem/displacement.csv')
        if not math.isclose(avg['area_mm2'],row['surface_area_mm2'],rel_tol=1e-12) or not math.isclose(avg['mean_uz_mm'],row['production_mean_uz_mm'],rel_tol=1e-12,abs_tol=1e-12):raise ValueError('production metric mismatch')
        for order in (1,2):
            value=json.loads((root/f'skfem_{h}_p{order}.json').read_text());field='reference_p'+str(order)+'_mm'
            if value['order']!=order or value['metric']!=p['metric'] or value['young_mpa']!=d['material']['young_mpa'] or value['poisson']!=d['material']['poisson'] or value['force_n']!=d['load']['force_n'] or value['traction']!='uniform -Z on x_max, triangular integration' or value['clamp']!='x_min all displacement components' or not math.isclose(value['end_surface_area_mm2'],row['surface_area_mm2'],rel_tol=1e-9) or abs(value['load_resultant_z_n']+d['load']['force_n'])>1e-8 or value['relative_linear_residual']>1e-8 or value['value_mm']!=row[field]:raise ValueError('reference scope or value mismatch')
            with tempfile.TemporaryDirectory(prefix='ives-ref-verify-') as tmp:
                out=Path(tmp)/'recomputed.json';cmd=[sys.executable,'-m','ives.independent_solver','--mesh',str(child/'cad/mesh3d.msh'),'--order',str(order),'--young',str(d['material']['young_mpa']),'--poisson',str(d['material']['poisson']),'--force',str(d['load']['force_n']),'--output',str(out)]
                proc=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True,timeout=180,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'})
                if proc.returncode:raise ValueError('reference recomputation failed')
                fresh=json.loads(out.read_text())
                if fresh['solver_version']!=value['solver_version'] or fresh['scipy_version']!=value['scipy_version'] or fresh['dofs']!=value['dofs'] or not math.isclose(fresh['value_mm'],value['value_mm'],rel_tol=1e-8,abs_tol=1e-10):raise ValueError('reference recomputation mismatch')
        if not math.isclose(abs(row['production_mean_uz_mm']-row['reference_p1_mm']),row['p1_agreement_mm'],abs_tol=1e-14):raise ValueError('reference difference mismatch')
    p2=abs(rows[1]['reference_p2_mm']-rows[0]['reference_p2_mm'])/abs(rows[1]['reference_p2_mm']);gap=abs(rows[1]['production_mean_uz_mm']-rows[1]['reference_p2_mm'])/abs(rows[1]['reference_p2_mm']);passed=all(x['p1_agreement_mm']<=p['max_p1_agreement_mm'] for x in rows) and p2<=p['max_p2_relative_change'] and gap<=p['max_p1_p2_relative_gap']
    if not math.isclose(p2,res['p2_relative_change'],abs_tol=1e-14) or not math.isclose(gap,res['p1_p2_relative_gap'],abs_tol=1e-14) or res['numerical_verification']!=('SUPPORTED_METRIC_ONLY' if passed else 'INDETERMINATE'):raise ValueError('independent decision mismatch')
    return {'integrity':'verified','study_id':m['study_id'],'physical_id':m['physical_id'],'decision':res['numerical_verification']}
