"""Deterministic bounded P1/P2 planning for a narrow matched structural goal."""
from dataclasses import asdict,dataclass
import hashlib,importlib.util,json,math,os,re,resource,shutil,subprocess,sys,tempfile,time,uuid
from pathlib import Path
from .chain import digest,execute as execute_p1,input_file,verify as verify_child,write
from .independent_study import end_average
from .p2_validate import inspect as inspect_vtk
ROOT=Path(__file__).resolve().parents[1]

@dataclass(frozen=True)
class Method:
    method_id:str
    role:str
    element:str
    dependencies:tuple
    scope:str
    source:str
    resource_limit:str

REGISTRY={m.method_id:m for m in (
    Method('ives_p1_surface','primary','tet4 linear displacement',('gmsh_step_mesh',),'isotropic linear, x_min clamp, uniform -Z surface traction on x_max','structural/run_fem3d.py','180 s per legacy subprocess'),
    Method('skfem_p2_surface','alternative','tet10 quadratic displacement on tet4 geometry',('ives_p1_surface',),'same material/load/constraint and area-mean end metric','ives/p2_adapter.py','10000 tetrahedra, 50000 DOFs, 180 s'),
)}

@dataclass(frozen=True)
class Case:
    physical_id:str
    goal:str
    geometry_sha256:str
    document_sha256:str
    units:dict
    method_scope:str

def validate_protocol(p):
    wanted={'schema':'ives-adaptive-protocol-v1','goal':'area_mean_uz_on_x_max_mm','initial_mesh_mm':[5,3],'escalation_mesh_mm':2.5,'load':'uniform_surface_xmax_negative_z','constraint':'clamp_xmin','material_model':'isotropic_linear_elastic','trigger_p1_p2_relative_gap':.05,'trigger_p2_relative_change':.02,'max_solver_seconds':180,'max_p2_tetrahedra':10000,'max_p2_dofs':50000,'max_p2_address_space_mib':3072,'max_p1_p2_attempts':6,'gate_policy':'trend-only; no numerical requirement approval without independent matched P2 and geometry verification'}
    if p!=wanted:raise ValueError('unsupported or altered adaptive protocol')

def physical_case(source,d):
    geo=input_file(source.parent,d['geometry'],{'.step','.stp'});doc=input_file(source.parent,d['document'],{'.txt','.pdf'});physical=dict(d);physical.pop('mesh_mm',None)
    if d.get('load',{}).get('distribution')!='uniform_surface' or (d['load'].get('plane'),d['load'].get('direction'),d['boundary'].get('fixed_plane'))!=('x_max','-Z','x_min'):raise ValueError('adaptive method scope requires uniform surface traction -Z, clamp x_min')
    pid=hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':')).encode()+geo.read_bytes()+doc.read_bytes()).hexdigest()
    return Case(pid,'area_mean_uz_on_x_max_mm',digest(geo),digest(doc),{'length':'mm','force':'N','stress':'MPa'},'uniform x_max traction, x_min clamp, isotropic linear elasticity'),physical,geo,doc

def plan(source,d,protocol):
    validate_protocol(protocol);case,physical,geo,doc=physical_case(source,d)
    available=importlib.util.find_spec('skfem') is not None
    return {'schema':'ives-adaptive-plan-v1','case':asdict(case),'methods':[asdict(x) for x in REGISTRY.values()],'selection':[{'method':'ives_p1_surface','state':'SELECTED','reason':'preserved baseline and provides mesh dependency'},{'method':'skfem_p2_surface','state':'SELECTED' if available else 'BLOCKED','reason':'matched higher-order alternative' if available else 'scikit-fem unavailable'}], 'initial_mesh_mm':protocol['initial_mesh_mm'],'conditional_mesh_mm':protocol['escalation_mesh_mm'],'trigger':'P1/P2 gap > 5% or P2 intermesh change > 2%; at most one escalation', 'physical_case':physical},geo,doc

def save_state(root,state):write(root/'state.json',state)

def run(dossier,protocol_file,output):
    root=Path(output).resolve()/uuid.uuid4().hex;root.mkdir(parents=True,exist_ok=False);state={'schema':'ives-adaptive-state-v1','run_id':root.name,'state':'VALIDATING','attempts':[]};save_state(root,state)
    try:
        source=Path(dossier).resolve(strict=True);d=json.loads(source.read_text());p=json.loads(Path(protocol_file).read_text());planned,geo,doc=plan(source,d,p);write(root/'protocol.json',p);write(root/'plan.json',planned);(root/'source').mkdir()
        for n in ('p2_adapter.py','p2_validate.py','adaptive.py'):shutil.copy2(ROOT/'ives'/n,root/'source'/n)
        shutil.copy2(ROOT/'structural/run_fem3d.py',root/'source/run_fem3d.py');state['physical_id']=planned['case']['physical_id'];state['state']='RUNNING';save_state(root,state)
        rows=[];mesh_levels=list(p['initial_mesh_mm']);escalation=False;step=0;started=time.monotonic()
        while step<len(mesh_levels):
            h=mesh_levels[step];label=str(h).replace('.','_');row={'mesh_mm':h,'selected_reason':'initial protocol' if step<2 else state['escalation_reason']};inp=root/'inputs'/label;inp.mkdir(parents=True)
            shutil.copy2(geo,inp/geo.name);shutil.copy2(doc,inp/doc.name);child=dict(d);child['mesh_mm']=h;write(inp/'dossier.json',child)
            try:
                start=time.monotonic();production=execute_p1(inp/'dossier.json',root/'p1_runs');verify_child(production);avg=end_average(production/'cad/mesh3d.msh',production/'fem/displacement.csv');cad=json.loads((production/'cad/summary.json').read_text());r1=json.loads((production/'fem/summary.json').read_text());
                row['p1']={'state':'COMPLETED','run_id':production.name,'value_mm':avg['mean_uz_mm'],'seconds':time.monotonic()-start,'tetrahedra':cad['tetrahedra'],'nodes':cad['nodes'],'min_edge_ratio':cad['minimum_edge_ratio'],'nominal_thickness_over_target_h':(cad['bbox_mm'][5]-cad['bbox_mm'][2])/h,'moment_nmm':r1['boundary_evidence']['applied_moment_about_origin_nmm'],'force_n':r1['boundary_evidence']['applied_resultant_n']}
            except Exception as exc:
                row['p1']={'state':'FAILED','error':str(exc)};row['p2']={'state':'BLOCKED','reason':'mesh dependency failed'};rows.append(row);state['attempts']=rows;save_state(root,state);step+=1;continue
            state['attempts']=rows+[row];save_state(root,state)
            if importlib.util.find_spec('skfem') is None:
                row['p2']={'state':'BLOCKED','reason':'scikit-fem unavailable'}
            else:
                out=root/'p2_runs'/label;out.parent.mkdir(exist_ok=True);log=root/('p2_'+label+'.log');cmd=[sys.executable,'-m','ives.p2_adapter','--mesh',str(production/'cad/mesh3d.msh'),'--out',str(out),'--young',str(d['material']['young_mpa']),'--poisson',str(d['material']['poisson']),'--force',str(d['load']['force_n'])]
                try:
                    def set_memory_limit():
                        limit=p['max_p2_address_space_mib']*1024*1024;resource.setrlimit(resource.RLIMIT_AS,(limit,limit))
                    proc=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True,timeout=p['max_solver_seconds'],env={**os.environ,'OPENBLAS_NUM_THREADS':'1'},preexec_fn=set_memory_limit);log.write_text(proc.stdout+'\n'+proc.stderr)
                    if proc.returncode:raise RuntimeError('P2 solver exited '+str(proc.returncode))
                    r=json.loads((out/'result.json').read_text());field=inspect_vtk(out/'fields_p2.vtk')
                    if not math.isclose(r['mean_uz_mm'],field['mean_uz_mm'],abs_tol=1e-9) or r['vtk_points']!=field['vtk_points'] or r['vtk_cells']!=field['vtk_cells'] or not math.isclose(r['max_cell_mean_von_mises_mpa'],field['max_cell_mean_von_mises_mpa'],abs_tol=1e-9):raise ValueError('P2 field readback mismatch')
                    row['p2']={'state':'COMPLETED','value_mm':r['mean_uz_mm'],'dofs':r['dofs'],'seconds':r['wall_seconds'],'peak_rss_kib':r['peak_rss_kib'],'linear_residual':r['linear_residual'],'reaction_balance_n':r['reaction_balance_n'],'force_n':r['applied_force_n'],'moment_nmm':r['applied_moment_nmm'],'surface_area_mm2':r['end_surface_area_mm2'],'vtk':str((out/'fields_p2.vtk').relative_to(root)),'result':str((out/'result.json').relative_to(root))}
                except subprocess.TimeoutExpired:
                    log.write_text('P2 timed out after declared budget\n');row['p2']={'state':'FAILED','reason':'timeout','log':log.name}
                except Exception as exc:row['p2']={'state':'FAILED','reason':str(exc),'log':log.name}
            rows.append(row);state['attempts']=rows;save_state(root,state);step+=1
            if step==2 and len(rows)==2 and all(x.get('p2',{}).get('state')=='COMPLETED' for x in rows):
                fine=rows[-1];gap=abs(fine['p1']['value_mm']-fine['p2']['value_mm'])/max(abs(fine['p2']['value_mm']),1e-15);change=abs(rows[1]['p2']['value_mm']-rows[0]['p2']['value_mm'])/max(abs(rows[1]['p2']['value_mm']),1e-15)
                if gap>p['trigger_p1_p2_relative_gap'] or change>p['trigger_p2_relative_change']:
                    escalation=True;state['escalation_reason']=f'predeclared trigger: P1/P2 gap={gap:.6g}, P2 change={change:.6g}';mesh_levels.append(p['escalation_mesh_mm']);save_state(root,state)
        if len(rows)>3 or len(rows)*2>p['max_p1_p2_attempts']:raise ValueError('attempt budget exceeded')
        p2=[x for x in rows if x.get('p2',{}).get('state')=='COMPLETED'];complete=len(rows)==len(mesh_levels) and len(p2)==len(mesh_levels)
        changes=[abs(p2[i]['p2']['value_mm']-p2[i-1]['p2']['value_mm'])/max(abs(p2[i]['p2']['value_mm']),1e-15) for i in range(1,len(p2))]
        status='COMPLETED' if complete else 'PARTIAL';trend='STABLE_TREND_ONLY' if complete and len(p2)>=3 and all(x<=p['trigger_p2_relative_change'] for x in changes) else 'INDETERMINATE'
        decision={'metric':p['goal'],'numerical_verification':'INDETERMINATE','trend':trend,'reason':'A stable P2 trend alone does not establish geometry convergence or independent matched P2 verification.','physical_validation':'NOT_PERFORMED','engineering_acceptance':'NOT_ASSESSED','existing_peak_requirement':'NOT_ASSESSED: area-mean is not peak displacement'}
        result={'schema':'ives-adaptive-result-v1','run_id':root.name,'physical_id':planned['case']['physical_id'],'state':status,'rows':rows,'escalated':escalation,'p2_relative_changes':changes,'decision':decision,'elapsed_seconds':time.monotonic()-started,'source_revision':subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,text=True,capture_output=True).stdout.strip(),'working_tree_dirty':bool(subprocess.run(['git','status','--porcelain'],cwd=ROOT,text=True,capture_output=True).stdout.strip()),'source_sha256':{n:digest(root/'source'/n) for n in ('adaptive.py','p2_adapter.py','p2_validate.py','run_fem3d.py')}}
        write(root/'results.json',result);state['state']=status;state['attempts']=rows;state['decision']=decision;save_state(root,state)
        line='; '.join(f"h={x['mesh_mm']} mm: P1={x['p1'].get('value_mm','không có')}, P2={x['p2'].get('value_mm','không có')}" for x in rows)
        report=(f"# Kế hoạch thích ứng: kết cấu bracket\n\nCa vật lý: {planned['case']['physical_id']}\nMã chạy: {root.name}\n\n"
                f"Phương pháp: IVES P1 làm nền và scikit-fem P2 với cùng hình học, vật liệu, ngàm x_min và lực mặt −Z x_max. Đại lượng là chuyển vị z trung bình theo diện tích mặt tải, không phải chuyển vị cực đại.\n\n"
                f"Kết quả mm: {line}. Mức lưới bổ sung được chọn: {escalation}; lý do: {state.get('escalation_reason','không kích hoạt hoặc thiếu dữ liệu')}. Chênh tương đối P2: {changes}.\n\n"
                f"Xu hướng: {trend}; quyết định kiểm chứng số: KHÔNG XÁC ĐỊNH. Chưa có xác nhận độc lập P2 cùng phạm vi, hội tụ hình học hoặc xác nhận vật lý; không phê duyệt thiết kế. Các trường VTK dùng phần tử tứ diện bậc hai và ứng suất trung bình phần tử, không phải ứng suất cực đại.\n")
        (root/'report_vi.md').write_text(report,encoding='utf-8')
        files={str(x.relative_to(root)):digest(x) for x in sorted(root.rglob('*')) if x.is_file() and x!=root/'manifest.json'};write(root/'manifest.json',{'schema':'ives-adaptive-evidence-v1','run_id':root.name,'physical_id':result['physical_id'],'artifacts':files});return root
    except Exception as exc:
        state['state']='BLOCKED';state['error']=str(exc);save_state(root,state);write(root/'failure.json',state);raise

def verify(folder,expected_manifest=None,expected_case=None):
    root=Path(folder).resolve(strict=True);m=json.loads((root/'manifest.json').read_text());items=m.get('artifacts',{});required={'protocol.json','plan.json','results.json','state.json','report_vi.md','source/adaptive.py','source/p2_adapter.py','source/p2_validate.py','source/run_fem3d.py'}
    if m.get('schema')!='ives-adaptive-evidence-v1' or not isinstance(items,dict) or not required.issubset(items):raise ValueError('adaptive evidence incomplete')
    if expected_manifest and digest(root/'manifest.json')!=expected_manifest:raise ValueError('manifest digest mismatch')
    if expected_case and m.get('physical_id')!=expected_case:raise ValueError('unexpected physical case identity')
    for n,h in items.items():
        p=(root/n).resolve()
        if not p.is_relative_to(root) or not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h) or not p.is_file() or digest(p)!=h:raise ValueError('invalid artifact '+n)
    protocol=json.loads((root/'protocol.json').read_text());validate_protocol(protocol);plan_data=json.loads((root/'plan.json').read_text());result=json.loads((root/'results.json').read_text());state=json.loads((root/'state.json').read_text())
    if result['run_id']!=m['run_id'] or state['run_id']!=m['run_id'] or result['physical_id']!=m['physical_id'] or plan_data['case']['physical_id']!=m['physical_id'] or state['attempts']!=result['rows'] or state['state']!=result['state']:raise ValueError('adaptive lineage mismatch')
    if result['decision']['numerical_verification']!='INDETERMINATE' or state.get('decision')!=result['decision'] or result['decision'].get('physical_validation')!='NOT_PERFORMED' or result['decision'].get('engineering_acceptance')!='NOT_ASSESSED' or result['decision'].get('existing_peak_requirement')!='NOT_ASSESSED: area-mean is not peak displacement':raise ValueError('unsafe or mismatched decision')
    if len(result['rows'])>3 or result['decision']['metric']!=protocol['goal']:raise ValueError('scope or budget mismatch')
    if set(result['source_sha256'])!={'adaptive.py','p2_adapter.py','p2_validate.py','run_fem3d.py'}:raise ValueError('missing source identities')
    if digest(ROOT/'ives/p2_adapter.py')!=result['source_sha256']['p2_adapter.py'] or digest(ROOT/'ives/p2_validate.py')!=result['source_sha256']['p2_validate.py'] or digest(ROOT/'structural/run_fem3d.py')!=result['source_sha256']['run_fem3d.py']:raise ValueError('installed implementation differs; use matching source revision')
    for n,h in result['source_sha256'].items():
        if 'source/'+n not in items or digest(root/'source'/n)!=h:raise ValueError('source mismatch')
    if len(result['rows']) not in (2,3) or [x['mesh_mm'] for x in result['rows'][:2]]!=protocol['initial_mesh_mm'] or (len(result['rows'])==3 and result['rows'][2]['mesh_mm']!=protocol['escalation_mesh_mm']):raise ValueError('unexpected adaptive mesh sequence')
    if result['escalated']!=(len(result['rows'])==3):raise ValueError('escalation state mismatch')
    valid_p2=[x for x in result['rows'] if x['p2']['state']=='COMPLETED']
    actual_changes=[abs(valid_p2[i]['p2']['value_mm']-valid_p2[i-1]['p2']['value_mm'])/max(abs(valid_p2[i]['p2']['value_mm']),1e-15) for i in range(1,len(valid_p2))]
    if len(actual_changes)!=len(result['p2_relative_changes']) or any(not math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-14) for a,b in zip(actual_changes,result['p2_relative_changes'])):raise ValueError('P2 change calculation mismatch')
    complete=all(x.get('p2',{}).get('state')=='COMPLETED' for x in result['rows'])
    expected_trend='STABLE_TREND_ONLY' if complete and len(valid_p2)>=3 and all(x<=protocol['trigger_p2_relative_change'] for x in actual_changes) else 'INDETERMINATE'
    if result['state']!=('COMPLETED' if complete else 'PARTIAL') or result['decision'].get('trend')!=expected_trend:raise ValueError('adaptive status or trend mismatch')
    if len(valid_p2)>=2 and all(x['p1']['state']=='COMPLETED' and x['p2']['state']=='COMPLETED' for x in result['rows'][:2]):
        first=result['rows'][:2];gap=abs(first[1]['p1']['value_mm']-first[1]['p2']['value_mm'])/max(abs(first[1]['p2']['value_mm']),1e-15);change=abs(first[1]['p2']['value_mm']-first[0]['p2']['value_mm'])/max(abs(first[1]['p2']['value_mm']),1e-15);trigger=gap>protocol['trigger_p1_p2_relative_gap'] or change>protocol['trigger_p2_relative_change']
        if trigger!=result['escalated']:raise ValueError('adaptive escalation mismatch')
    for row in result['rows']:
        if row['p1']['state']!='COMPLETED':continue
        rid=row['p1']['run_id'];prefix='p1_runs/'+rid+'/'
        if not re.fullmatch('[0-9a-f]{32}',rid) or prefix+'manifest.json' not in items:raise ValueError('missing P1 child')
        child=root/'p1_runs'/rid;verify_child(child);n=json.loads((child/'normalized_case.json').read_text());common=dict(n['dossier']);common.pop('mesh_mm',None);pid=hashlib.sha256(json.dumps(common,sort_keys=True,separators=(',',':')).encode()+(child/'inputs/geometry.step').read_bytes()+(child/n.get('document_artifact','inputs/technical.txt')).read_bytes()).hexdigest()
        avg=end_average(child/'cad/mesh3d.msh',child/'fem/displacement.csv')
        if pid!=m['physical_id'] or n['dossier']['mesh_mm']!=row['mesh_mm'] or not math.isclose(avg['mean_uz_mm'],row['p1']['value_mm'],abs_tol=1e-10):raise ValueError('P1 case or metric mismatch')
        if row['p2']['state']=='COMPLETED':
            q=row['p2'];paths=[q['vtk'],q['result']]
            if any(x not in items for x in paths):raise ValueError('missing P2 artifacts')
            p2=json.loads((root/q['result']).read_text());field=inspect_vtk(root/q['vtk']);inputs=p2['input'];d=n['dossier']
            if inputs!={'young_mpa':d['material']['young_mpa'],'poisson':d['material']['poisson'],'force_n':d['load']['force_n'],'clamp':'x_min','traction':'uniform -Z on x_max'} or p2['order']!=2 or p2['tetrahedra']!=row['p1']['tetrahedra'] or p2['dofs']>protocol['max_p2_dofs'] or p2['linear_residual']>1e-8:raise ValueError('P2 scope mismatch')
            if field['vtk_points']!=p2['vtk_points'] or field['vtk_cells']!=p2['vtk_cells'] or not math.isclose(field['mean_uz_mm'],p2['mean_uz_mm'],abs_tol=1e-9) or not math.isclose(q['value_mm'],p2['mean_uz_mm'],abs_tol=1e-12) or not math.isclose(field['max_cell_mean_von_mises_mpa'],p2['max_cell_mean_von_mises_mpa'],abs_tol=1e-9):raise ValueError('P2 field or metric mismatch')
            with tempfile.TemporaryDirectory(prefix='ives-p2-verify-') as tmp:
                out=Path(tmp)/'out';cmd=[sys.executable,'-m','ives.p2_adapter','--mesh',str(child/'cad/mesh3d.msh'),'--out',str(out),'--young',str(d['material']['young_mpa']),'--poisson',str(d['material']['poisson']),'--force',str(d['load']['force_n'])]
                def set_memory_limit():
                    limit=protocol['max_p2_address_space_mib']*1024*1024;resource.setrlimit(resource.RLIMIT_AS,(limit,limit))
                fresh=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True,timeout=protocol['max_solver_seconds'],env={**os.environ,'OPENBLAS_NUM_THREADS':'1'},preexec_fn=set_memory_limit)
                if fresh.returncode:raise ValueError('P2 replay failed')
                checked=json.loads((out/'result.json').read_text())
                if checked['solver_version']!=p2['solver_version'] or checked['scipy_version']!=p2['scipy_version'] or checked['dofs']!=p2['dofs'] or not math.isclose(checked['mean_uz_mm'],p2['mean_uz_mm'],rel_tol=1e-8,abs_tol=1e-10) or not math.isclose(checked['max_cell_mean_von_mises_mpa'],p2['max_cell_mean_von_mises_mpa'],rel_tol=1e-7,abs_tol=1e-9):raise ValueError('P2 replay result mismatch')
    if result['physical_id'] not in (root/'report_vi.md').read_text():raise ValueError('report case mismatch')
    return {'integrity':'verified','run_id':m['run_id'],'physical_id':m['physical_id'],'decision':result['decision']['numerical_verification'],'state':result['state']}
