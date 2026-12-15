"""Predeclared, bounded mesh-refinement study; evidence is not physical validation."""
import hashlib,json,math,re,shutil,uuid
from pathlib import Path
from .chain import execute, input_file, digest, write

def run(dossier,protocol_path,output):
    source=Path(dossier).resolve(strict=True);d=json.loads(source.read_text());p=json.loads(Path(protocol_path).read_text())
    meshes=p.get('mesh_mm');limit=p.get('max_relative_change')
    expected_mode={'equal_nodal_xmax_negative_z':'equal_nodal','uniform_surface_xmax_negative_z':'uniform_surface'}.get(p.get('load'))
    if d.get('load',{}).get('distribution','equal_nodal')!=expected_mode:raise ValueError('protocol load does not match dossier')
    if p.get('model')!='legacy_linear_tet4' or p.get('metric')!='max_displacement_mm' or p.get('load') not in ('equal_nodal_xmax_negative_z','uniform_surface_xmax_negative_z') or p.get('constraint')!='clamp_xmin':raise ValueError('unsupported study scope')
    if not isinstance(meshes,list) or len(meshes)!=3 or not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and 2<=v<=10 for v in meshes) or not meshes[0]>meshes[1]>meshes[2]:raise ValueError('three descending mesh sizes 2..10 mm required')
    if not isinstance(limit,(int,float)) or isinstance(limit,bool) or not 0<limit<=.1:raise ValueError('tolerance must be > 0 and <= 0.1')
    geo=input_file(source.parent,d.get('geometry'),{'.step','.stp'});doc=input_file(source.parent,d.get('document'),{'.txt','.pdf'})
    physical=dict(d);physical.pop('mesh_mm',None);physical_id=hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':')).encode()+geo.read_bytes()+doc.read_bytes()).hexdigest()
    root=Path(output).resolve()/uuid.uuid4().hex;root.mkdir(parents=True);write(root/'protocol.json',p);write(root/'physical_case.json',{'physical_id':physical_id,'dossier_without_mesh':physical,'geometry_sha256':digest(geo),'document_sha256':digest(doc)})
    rows=[]
    try:
        for i,h in enumerate(meshes):
            inp=root/'inputs'/str(i);inp.mkdir(parents=True);shutil.copy2(geo,inp/geo.name);shutil.copy2(doc,inp/doc.name);child=dict(d);child['mesh_mm']=h;write(inp/'dossier.json',child)
            result=execute(inp/'dossier.json',root/'runs');a=json.loads((result/'assessment.json').read_text());c=json.loads((result/'cad/summary.json').read_text());f=json.loads((result/'fem/summary.json').read_text());b=f['boundary_evidence']
            rows.append({'mesh_mm':h,'run_id':result.name,'value_mm':a['requirement']['value_mm'],'max_stress_mpa':a['stress_mpa'],'nodes':c['nodes'],'tetrahedra':c['tetrahedra'],'min_edge_ratio':c['minimum_edge_ratio'],'loaded_nodes':len(b['loaded_node_tags']),'load_mode':b.get('load_mode','equal_nodal'),'loaded_area_mm2':b.get('loaded_area_mm2'),'force_n':b['applied_resultant_n'],'moment_nmm':b['applied_moment_about_origin_nmm']})
        changes=[abs(rows[i]['value_mm']-rows[i-1]['value_mm'])/max(abs(rows[i]['value_mm']),1e-15) for i in (1,2)]
        state='STABLE_TREND_ONLY' if all(x<=limit for x in changes) else 'UNSTABLE'
        write(root/'results.json',{'schema':'ives-refinement-v1','study_id':root.name,'physical_id':physical_id,'results':rows,'relative_change_vs_finer':changes,'threshold':limit,'trend':state,'numerical_verification':'NOT_ESTABLISHED','physical_validation':'NOT_PERFORMED','reason':'mesh trend alone is insufficient without independent benchmark and model/load verification'})
        files={str(x.relative_to(root)):digest(x) for x in root.rglob('*') if x.is_file() and x!=root/'manifest.json'};write(root/'manifest.json',{'schema':'ives-refinement-evidence-v1','study_id':root.name,'physical_id':physical_id,'artifacts':files})
        return root
    except Exception as exc:
        write(root/'failure.json',{'state':'BLOCKED','error':str(exc),'completed_runs':rows});raise

def verify(folder,expected_manifest=None):
    from .chain import verify as verify_child
    root=Path(folder).resolve(strict=True);p=root/'manifest.json';m=json.loads(p.read_text());items=m.get('artifacts',{})
    if m.get('schema')!='ives-refinement-evidence-v1' or not {'protocol.json','physical_case.json','results.json'}.issubset(items):raise ValueError('invalid refinement manifest')
    if expected_manifest and digest(p)!=expected_manifest:raise ValueError('manifest digest mismatch')
    for n,h in items.items():
        path=(root/n).resolve()
        if not path.is_relative_to(root) or not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h) or not path.is_file() or digest(path)!=h:raise ValueError('invalid refinement artifact '+n)
    res=json.loads((root/'results.json').read_text());phys=json.loads((root/'physical_case.json').read_text());protocol=json.loads((root/'protocol.json').read_text())
    if res['study_id']!=m['study_id'] or res['physical_id']!=m['physical_id'] or phys['physical_id']!=m['physical_id'] or len(res['results'])!=3:raise ValueError('study identity mismatch')
    scope={'equal_nodal_xmax_negative_z':'equal_nodal','uniform_surface_xmax_negative_z':'uniform_surface'}.get(protocol.get('load'))
    if scope is None or phys['dossier_without_mesh']['load'].get('distribution','equal_nodal')!=scope or protocol.get('model')!='legacy_linear_tet4' or protocol.get('metric')!='max_displacement_mm' or protocol.get('constraint')!='clamp_xmin':raise ValueError('study scope mismatch')
    changes=[abs(res['results'][i]['value_mm']-res['results'][i-1]['value_mm'])/max(abs(res['results'][i]['value_mm']),1e-15) for i in (1,2)]
    trend='STABLE_TREND_ONLY' if all(x<=protocol['max_relative_change'] for x in changes) else 'UNSTABLE'
    if changes!=res['relative_change_vs_finer'] or trend!=res['trend'] or res['threshold']!=protocol['max_relative_change'] or res['numerical_verification']!='NOT_ESTABLISHED': raise ValueError('study evaluation mismatch')
    for i,row in enumerate(res['results']):
        cid=row['run_id'];prefix='runs/'+cid+'/'
        if not re.fullmatch('[a-f0-9]{32}',cid) or prefix+'manifest.json' not in items:raise ValueError('missing run manifest')
        child=root/'runs'/cid;verify_child(child);a=json.loads((child/'assessment.json').read_text());n=json.loads((child/'normalized_case.json').read_text());d=n['dossier'];phys_d=dict(d);phys_d.pop('mesh_mm',None)
        cad=json.loads((child/'cad/summary.json').read_text());fem=json.loads((child/'fem/summary.json').read_text());b=fem['boundary_evidence']
        if row['nodes']!=cad['nodes'] or row['tetrahedra']!=cad['tetrahedra'] or row['max_stress_mpa']!=a['stress_mpa'] or row['loaded_nodes']!=len(b['loaded_node_tags']) or row['force_n']!=b['applied_resultant_n'] or row['moment_nmm']!=b['applied_moment_about_origin_nmm']:raise ValueError('study metrics mismatch')
        if 'load_mode' in row and (row['load_mode']!=b.get('load_mode','equal_nodal') or row.get('loaded_area_mm2')!=b.get('loaded_area_mm2')):raise ValueError('study load mode mismatch')
        if phys_d!=phys['dossier_without_mesh'] or n['geometry_sha256']!=phys['geometry_sha256'] or n['document_sha256']!=phys['document_sha256'] or row['mesh_mm']!=protocol['mesh_mm'][i] or row['mesh_mm']!=d['mesh_mm'] or row['value_mm']!=a['requirement']['value_mm']:raise ValueError('study child scope or result mismatch')
    return {'integrity':'verified','study_id':m['study_id'],'physical_id':m['physical_id']}
