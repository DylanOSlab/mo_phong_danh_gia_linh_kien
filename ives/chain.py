"""Synthetic/structured dossier -> isolated real CAD/FEM run -> evidence package."""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

from .core import registered_route

ROOT = Path(__file__).resolve().parents[1]

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def write(p, data):
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)+'\n', encoding='utf-8')

def valid_number(v, low, high):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and low <= v <= high

def source(d, name):
    if not isinstance(d.get('source'), str) or not d['source'].strip():
        raise ValueError(f'{name}: explicit source is required')

def input_file(root, name, extensions):
    if not isinstance(name, str) or Path(name).name != name or Path(name).suffix.lower() not in extensions:
        raise ValueError('input must be a supported filename in dossier directory')
    path = (root / name).resolve(strict=True)
    if path.parent != root or not path.is_file() or path.stat().st_size > 10_000_000:
        raise ValueError('invalid or oversized input')
    return path

def verify(folder, expected_case=None, expected_manifest=None):
    folder=Path(folder).resolve(); manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('schema')=='ives-p2-patch-evidence-v1':
        from .p2_patch import verify as verify_patch
        if expected_case: raise ValueError('expected case not applicable to patch')
        return verify_patch(folder,expected_manifest)
    if manifest.get('schema')=='ives-adaptive-evidence-v1':
        from .adaptive import verify as verify_adaptive
        if expected_case: raise ValueError('expected case not applicable to generic adaptive verify')
        return verify_adaptive(folder,expected_manifest)
    if manifest.get('schema')=='ives-axial-reference-evidence-v1':
        from .axial_reference import verify as verify_axial
        if expected_case: raise ValueError('expected case not applicable to generic verify; use axial decision')
        return verify_axial(folder,expected_manifest)
    if manifest.get('schema')=='ives-independent-study-evidence-v1':
        from .independent_study import verify as verify_independent
        if expected_case: raise ValueError('expected case not applicable to independent study')
        return verify_independent(folder,expected_manifest)
    if manifest.get('schema')=='ives-affine-benchmark-evidence-v1':
        from .benchmark3d import verify as verify_benchmark
        if expected_case: raise ValueError('expected case not applicable to benchmark')
        return verify_benchmark(folder,expected_manifest)
    if manifest.get('schema')=='ives-doe-evidence-v1':
        from .doe import verify as verify_doe
        if expected_case: raise ValueError('expected case not applicable to DOE')
        return verify_doe(folder,expected_manifest)
    if manifest.get('schema')=='ives-refinement-evidence-v1':
        from .refinement import verify as verify_refinement
        if expected_case: raise ValueError('expected case not applicable to refinement')
        return verify_refinement(folder,expected_manifest)
    if manifest.get('schema')=='ives-study-evidence-v1':
        from .study import verify as verify_study
        if expected_case: raise ValueError('expected case is not applicable to a study')
        return verify_study(folder,expected_manifest)
    if manifest.get('schema') in ('ives-component-evidence-v1','ives-component-evidence-v2'):
        from .assessment import verify as verify_component
        return verify_component(folder,expected_case,expected_manifest)
    if manifest.get('schema')=='ives-beam-evidence-v1':
        from .beam import verify_beam
        return verify_beam(folder,expected_case,expected_manifest)
    required={'inputs/dossier.json','inputs/geometry.step','normalized_case.json','extraction.json','validation.json','plan.json','cad/mesh3d.msh','cad/summary.json','fem/summary.json','fem/displacement.csv','fem/stress.csv','assessment.json','report_vi.md','mesh.log','fem.log'}
    if manifest.get('schema') not in ('ives-evidence-v1','ives-evidence-v2','ives-evidence-v3') or not isinstance(manifest.get('artifacts'), dict) or not required.issubset(manifest['artifacts']):
        raise ValueError('missing mandatory artifacts or invalid schema')
    if manifest.get('schema') in ('ives-evidence-v2','ives-evidence-v3') and not {'geometry_check.json','inputs/replay.json'}.issubset(manifest['artifacts']): raise ValueError('missing version 2 artifacts')
    if not re.fullmatch(r'[0-9a-f]{64}', str(manifest.get('case_id',''))) or not re.fullmatch(r'[0-9a-f]{32}', str(manifest.get('run_id',''))):
        raise ValueError('invalid case or run identity')
    if expected_case and manifest['case_id'] != expected_case: raise ValueError('unexpected case identity')
    if expected_manifest and digest(folder/'manifest.json') != expected_manifest: raise ValueError('unexpected manifest digest')
    for name, expected in manifest['artifacts'].items():
        path=(folder/name).resolve()
        if not path.is_relative_to(folder) or not re.fullmatch(r'[0-9a-f]{64}', expected) or not path.is_file() or digest(path)!=expected:
            raise ValueError(f'missing, altered or invalid artifact: {name}')
    result=json.loads((folder/'assessment.json').read_text(encoding='utf-8'))
    normalized=json.loads((folder/'normalized_case.json').read_text(encoding='utf-8'))
    saved=(folder/'inputs/dossier.json').read_bytes()
    document_artifact=normalized.get('document_artifact','inputs/technical.txt')
    if document_artifact not in ('inputs/technical.txt','inputs/technical.pdf') or document_artifact not in manifest['artifacts']: raise ValueError('missing or unsupported document artifact')
    case_hash=hashlib.sha256(saved+(folder/'inputs/geometry.step').read_bytes()+(folder/document_artifact).read_bytes()).hexdigest()
    report=(folder/'report_vi.md').read_text(encoding='utf-8')
    dossier=normalized['dossier'];fem=json.loads((folder/'fem/summary.json').read_text());cad=json.loads((folder/'cad/summary.json').read_text())
    inputs=fem['input'];requirement=result['requirement']
    if inputs['young_mpa']!=dossier['material']['young_mpa'] or inputs['poisson']!=dossier['material']['poisson'] or inputs['force_n']!=dossier['load']['force_n'] or inputs['fixed_plane']!='x_min' or inputs['load_plane']!='x_max' or inputs['load_direction']!='-Z' or inputs.get('load_mode','equal_nodal')!=dossier['load'].get('distribution','equal_nodal') or cad['mesh_size_mm']!=dossier['mesh_mm']:raise ValueError('solver input mismatch')
    if requirement['value_mm']!=fem['max_displacement_mm'] or requirement['limit_mm']!=dossier['requirement']['max_displacement_mm'] or result['stress_mpa']!=fem['max_von_mises_mpa'] or fem['nodes']!=cad['nodes'] or fem['tetrahedra']!=cad['tetrahedra']:raise ValueError('solver result mismatch')
    if result.get('mesh_sha256') != digest(folder/'cad/mesh3d.msh') or case_hash != manifest['case_id'] or normalized.get('case_id') != case_hash:
        raise ValueError('mesh or input case mismatch')
    if manifest['case_id'] not in report or manifest['run_id'] not in report:
        raise ValueError('report identity mismatch')
    if result['run_id'] != manifest['run_id'] or result['case_id'] != manifest['case_id']:
        raise ValueError('case/run mismatch')
    return {'integrity': 'verified', 'case_id': manifest['case_id'], 'run_id': manifest['run_id']}

def execute(dossier_path, output):
    dossier_path=Path(dossier_path).resolve(strict=True); base=dossier_path.parent
    raw=dossier_path.read_bytes()
    if len(raw)>1_000_000: raise ValueError('dossier too large')
    d=json.loads(raw); material=d['material']; load=d['load']; boundary=d['boundary']; req=d['requirement']
    for value, name in [(material,'material'),(load,'load'),(boundary,'boundary'),(req,'requirement')]: source(value,name)
    if not isinstance(d.get('component_id'),str) or not d['component_id'].strip() or not isinstance(material.get('name'),str) or not material['name'].strip(): raise ValueError('component and material names required')
    for obj,key,lo,hi in [(material,'young_mpa',100,200000),(material,'poisson',0,.489999),(load,'force_n',.1,1000),(d,'mesh_mm',1,20),(req,'max_displacement_mm',0.0000001,1e9)]:
        if not valid_number(obj.get(key),lo,hi): raise ValueError(f'invalid or missing {key}')
    if (load.get('direction'),load.get('plane'),boundary.get('fixed_plane')) != ('-Z','x_max','x_min'): raise ValueError('unsupported boundary/load conditions')
    load_mode=load.get('distribution','equal_nodal')
    if load_mode not in ('equal_nodal','uniform_surface'): raise ValueError('unsupported load distribution')
    geometry=input_file(base,d.get('geometry'),{'.step','.stp'}); document=input_file(base,d.get('document'),{'.txt','.pdf'})
    if document.suffix.lower()=='.pdf':
        try: from pypdf import PdfReader
        except ImportError as exc: raise ValueError('PDF extraction requires pypdf') from exc
        reader=PdfReader(str(document),strict=True)
        if reader.is_encrypted or not 1<=len(reader.pages)<=10: raise ValueError('encrypted, empty or oversized PDF is unsupported')
        text='\f'.join(page.extract_text() or '' for page in reader.pages)
        if len(text)>1_000_000: raise ValueError('extracted document exceeds limit')
    else: text=document.read_text(encoding='utf-8')
    if not text.strip(): raise ValueError('empty technical document')
    matches=list(re.finditer(r'Overall dimensions:\s*([\d.]+)\s*x\s*([\d.]+)\s*x\s*([\d.]+)',text,re.I))
    if len(matches)!=1: raise ValueError('expected exactly one overall dimensions statement')
    match=matches[0]
    if not match or not re.search(r'Units:\s*mm\b',text,re.I): raise ValueError('missing explicit mm overall dimensions in technical document')
    dimensions=[float(x) for x in match.groups()]
    facts={}
    for label,key,expected,unit in [('Young modulus','young_mpa',material['young_mpa'],'MPa'),('Load','force_n',load['force_n'],'N'),('Max displacement','max_displacement_mm',req['max_displacement_mm'],'mm')]:
        pattern=r'(?im)^\s*'+re.escape(label)+r':\s*([^\n\f]+)'
        statements=list(re.finditer(pattern,text))
        if len(statements)>1: raise ValueError('duplicate document fact: '+label)
        if not statements: continue
        item=statements[0]; parsed=re.fullmatch(r'\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*'+re.escape(unit)+r'\s*\.?\s*',item.group(1),re.I)
        if not parsed: raise ValueError('unsupported unit or format: '+label)
        value=float(parsed.group(1))
        if not math.isclose(value,float(expected),rel_tol=1e-9,abs_tol=1e-9): raise ValueError('document/structured conflict: '+label)
        facts[key]={'value':value,'unit':unit,'file':'inputs/technical'+document.suffix.lower(),'page':text[:item.start()].count('\f')+1,'line':text[:item.start()].split('\f')[-1].count('\n')+1}
    if not all(valid_number(x,.001,1e6) for x in dimensions): raise ValueError('invalid document dimensions')
    tolerance=d.get('dimension_tolerance_mm')
    if not valid_number(tolerance, 0.000001, 10): raise ValueError('explicit dimension_tolerance_mm required (0 < value <= 10)')
    identity=hashlib.sha256(raw+geometry.read_bytes()+document.read_bytes()).hexdigest()
    run_id=uuid.uuid4().hex; folder=Path(output).resolve()/run_id; folder.mkdir(parents=True, exist_ok=False)
    inp=folder/'inputs'; inp.mkdir(); shutil.copy2(dossier_path,inp/'dossier.json'); shutil.copy2(geometry,inp/'geometry.step'); docname='technical'+document.suffix.lower(); shutil.copy2(document,inp/docname)
    replay=dict(d); replay['geometry']='geometry.step'; replay['document']=docname; write(inp/'replay.json',replay)
    write(folder/'normalized_case.json', {'schema':'ives-structural-case-v1','case_id':identity,'units':{'length':'mm','stress':'MPa','force':'N'},'dossier':d,'geometry_sha256':digest(inp/'geometry.step'),'document_sha256':digest(inp/docname),'document_artifact':'inputs/'+docname})
    write(folder/'extraction.json', {'document':'inputs/'+docname,'text':text,'method':'bounded text PDF extraction' if docname.endswith('.pdf') else 'plain UTF-8 text','dimensions_mm':dimensions,'reconciled_facts':facts,'provenance':{'file':'inputs/'+docname,'page':text[:match.start()].count('\f')+1,'line':text[:match.start()].split('\f')[-1].count('\n')+1},'limitations':['Only explicit overall dimensions are interpreted; holes and GD&T are not assessed.']})
    write(folder/'validation.json', {'status':'supported_structured_inputs','unverified_document_facts':[x for x in ('young_mpa','force_n','max_displacement_mm') if x not in facts],'limitations':['Only explicitly labeled modulus, load and displacement requirement are reconciled; absent or other facts remain unverified.','No material verification or physical validation.']})
    write(folder/'plan.json', {'route':'static_linear_3d','steps':['STEP import and tetrahedral mesh','linear tetrahedral FEM','force balance check','displacement comparison','evidence and report'],'excluded':['nonlinear','dynamic','fatigue','manufacturing']})
    route=registered_route('static_linear_3d')
    adapters={'gmsh':('mesh',[sys.executable,str(ROOT/'cad/run_cad_mesh.py'),'--step',str(inp/'geometry.step'),'--output',str(folder/'cad'),'--mesh-mm',str(d['mesh_mm'])]),'scipy_fem3d':('fem',[sys.executable,str(ROOT/'structural/run_fem3d.py'),'--mesh',str(folder/'cad/mesh3d.msh'),'--out',str(folder/'fem'),'--young-mpa',str(material['young_mpa']),'--poisson',str(material['poisson']),'--force-n',str(load['force_n']),'--load-mode',load_mode])}
    commands=[adapters[name] for name in route]
    stages=[]
    try:
        for name,cmd in commands:
            p=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=180,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'})
            (folder/(name+'.log')).write_text(p.stdout+'\n'+p.stderr,encoding='utf-8'); stages.append({'stage':name,'command':cmd,'exit_code':p.returncode})
            if p.returncode: raise RuntimeError(f'{name} failed; see log')
            if name=='mesh':
                summary=json.loads((folder/'cad/summary.json').read_text())
                bounds=summary['bbox_mm']; actual=[bounds[i+3]-bounds[i] for i in range(3)]
                if any(abs(a-b)>tolerance for a,b in zip(actual,dimensions)):
                    raise ValueError(f'document/CAD dimension mismatch: document={dimensions}, CAD={actual}, tolerance={tolerance} mm')
                write(folder/'geometry_check.json',{'declared_mm':dimensions,'cad_extent_mm':actual,'tolerance_mm':tolerance,'hole':'not evaluated'})
        cad=json.loads((folder/'cad/summary.json').read_text()); fem=json.loads((folder/'fem/summary.json').read_text())
        if cad['nodes']!=fem['nodes'] or cad['tetrahedra']!=fem['tetrahedra'] or not all(math.isfinite(fem[k]) for k in ('max_displacement_mm','max_von_mises_mpa','force_balance_residual_n')): raise RuntimeError('mesh or numerical consistency failed')
        balance=fem['force_balance_residual_n'] < max(1e-6,.01*load['force_n'])
        if not balance: raise RuntimeError('force balance check failed')
        measured=fem['max_displacement_mm']; limit=req['max_displacement_mm']; outcome='below threshold' if measured<=limit else 'above threshold'
        versions={n:importlib.metadata.version(n) for n in ('gmsh','numpy','scipy')}
        revision=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,text=True,capture_output=True).stdout.strip() or 'unknown'
        dirty=bool(subprocess.run(['git','status','--porcelain'],cwd=ROOT,text=True,capture_output=True).stdout.strip())
        result={'case_id':identity,'run_id':run_id,'execution':'completed','stages':stages,'versions':versions,'source_revision':revision,'working_tree_dirty':dirty,'chain_source_sha256':digest(Path(__file__)),'mesh_sha256':digest(folder/'cad/mesh3d.msh'),'force_balance':'passed','numerical_verification':'limited sanity check only','physical_validation':'not performed','engineering_acceptance':'not assessed','requirement':{'metric':'maximum displacement','value_mm':measured,'limit_mm':limit,'raw_comparison':outcome,'decision':'INDETERMINATE','decision_reason':'No scope-matched numerical convergence verification has been established'},'stress_mpa':fem['max_von_mises_mpa']}
        write(folder/'assessment.json',result)
        report=f'''# Báo cáo đánh giá kỹ thuật — {d['component_id']}\n\nMã trường hợp: {identity}\nMã lần chạy: {run_id}\n\nHồ sơ gồm STEP và tài liệu văn bản mẫu. Vật liệu {material['name']}, mô đun {material['young_mpa']} MPa, hệ số Poisson {material['poisson']}; lực {load['force_n']} N theo -Z tại mặt x_max; mặt x_min ngàm. Các thông số là giả thiết được khai báo trong hồ sơ.\n\nPhương pháp: Gmsh/OpenCASCADE nhập STEP và chia lưới; FEM đàn hồi tuyến tính tứ diện bốn nút bằng SciPy. Lưới có {cad['nodes']} nút và {cad['tetrahedra']} phần tử.\n\nChuyển vị lớn nhất: {measured:.9g} mm; ứng suất von Mises lớn nhất: {fem['max_von_mises_mpa']:.9g} MPa. Sai số cân bằng lực: {fem['force_balance_residual_n']:.3g} N. So sánh số thô với ngưỡng chuyển vị minh họa {limit} mm: {outcome}. Quyết định về yêu cầu: KHÔNG XÁC ĐỊNH do chưa chứng minh hội tụ cho trường hợp này. Đây không phải chấp nhận thiết kế.\n\nĐã đối chiếu kích thước bao với CAD trong sai số khai báo {tolerance} mm; lỗ và dung sai hình học chưa được đối chiếu; chưa có kiểm tra hội tụ lưới, benchmark độc lập hay thử nghiệm vật lý. Chưa đánh giá mỏi, tải động, phi tuyến, công nghệ sản xuất hoặc độ bền thực tế. Không đủ bằng chứng kết luận an toàn hay phê duyệt sản xuất. Đề xuất kiểm tra điều kiện biên, tính chất vật liệu, hội tụ lưới và đối chiếu thí nghiệm trước khi sử dụng kết quả.\n'''
        (folder/'report_vi.md').write_text(report,encoding='utf-8')
        artifacts={str(p.relative_to(folder)):digest(p) for p in sorted(folder.rglob('*')) if p.is_file() and p.name!='manifest.json'}
        write(folder/'manifest.json',{'schema':'ives-evidence-v3','case_id':identity,'run_id':run_id,'artifacts':artifacts})
        verify(folder)
        return folder
    except Exception as exc:
        write(folder/'failure.json',{'case_id':identity,'run_id':run_id,'status':'failed','error':str(exc),'stages':stages})
        raise

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='action',required=True)
    run=sub.add_parser('run'); run.add_argument('dossier'); run.add_argument('--output',required=True)
    patch=sub.add_parser('p2-patch'); patch.add_argument('--protocol',required=True); patch.add_argument('--output',required=True)
    adaptive=sub.add_parser('adaptive'); adaptive.add_argument('dossier'); adaptive.add_argument('--protocol',required=True); adaptive.add_argument('--output',required=True)
    axial=sub.add_parser('axial3d'); axial.add_argument('--protocol',required=True); axial.add_argument('--output',required=True)
    axialgate=sub.add_parser('decide-axial'); axialgate.add_argument('study'); axialgate.add_argument('--physical-id',required=True); axialgate.add_argument('--manifest-sha256',required=True); axialgate.add_argument('--limit-mm',type=float,required=True); axialgate.add_argument('--requirement-source',required=True)
    gate=sub.add_parser('decide3d'); gate.add_argument('study'); gate.add_argument('--physical-id',required=True); gate.add_argument('--manifest-sha256',required=True); gate.add_argument('--limit-mm',type=float,required=True); gate.add_argument('--requirement-source',required=True)
    independent=sub.add_parser('compare3d'); independent.add_argument('dossier'); independent.add_argument('--protocol',required=True); independent.add_argument('--output',required=True)
    bench=sub.add_parser('benchmark3d'); bench.add_argument('--protocol',required=True); bench.add_argument('--output',required=True)
    doe=sub.add_parser('doe'); doe.add_argument('dossier'); doe.add_argument('--protocol',required=True); doe.add_argument('--output',required=True)
    refine=sub.add_parser('refine'); refine.add_argument('dossier'); refine.add_argument('--protocol',required=True); refine.add_argument('--output',required=True)
    study=sub.add_parser('study'); study.add_argument('study_file'); study.add_argument('--output',required=True)
    assess=sub.add_parser('assess'); assess.add_argument('dossier'); assess.add_argument('--output',required=True)
    beam=sub.add_parser('beam'); beam.add_argument('dossier'); beam.add_argument('--output',required=True)
    chk=sub.add_parser('verify'); chk.add_argument('run_directory'); chk.add_argument('--expected-case'); chk.add_argument('--expected-manifest')
    args=p.parse_args()
    try:
        if args.action=='run': print(execute(args.dossier,args.output))
        elif args.action=='p2-patch':
            from .p2_patch import run as run_patch
            print(run_patch(args.protocol,args.output))
        elif args.action=='adaptive':
            from .adaptive import run as run_adaptive
            print(run_adaptive(args.dossier,args.protocol,args.output))
        elif args.action=='axial3d':
            from .axial_reference import run as run_axial
            print(run_axial(args.protocol,args.output))
        elif args.action=='decide-axial':
            from .axial_reference import decide
            print(json.dumps(decide(args.study,args.physical_id,args.manifest_sha256,args.limit_mm,args.requirement_source),indent=2))
        elif args.action=='decide3d':
            from .gate import decide
            print(json.dumps(decide(args.study,args.physical_id,args.manifest_sha256,args.limit_mm,args.requirement_source),indent=2))
        elif args.action=='compare3d':
            from .independent_study import run as run_independent
            print(run_independent(args.dossier,args.protocol,args.output))
        elif args.action=='benchmark3d':
            from .benchmark3d import run as run_benchmark
            print(run_benchmark(args.protocol,args.output))
        elif args.action=='doe':
            from .doe import run as run_doe
            print(run_doe(args.dossier,args.protocol,args.output))
        elif args.action=='refine':
            from .refinement import run as run_refinement
            print(run_refinement(args.dossier,args.protocol,args.output))
        elif args.action=='study':
            from .study import run as run_study
            print(run_study(args.study_file,args.output))
        elif args.action=='assess':
            from .assessment import run as assess_component
            print(assess_component(args.dossier,args.output))
        elif args.action=='beam':
            from .beam import execute_beam
            print(execute_beam(args.dossier,args.output))
        else: print(json.dumps(verify(args.run_directory, args.expected_case, args.expected_manifest)))
    except (ValueError,KeyError,OSError,RuntimeError,subprocess.TimeoutExpired) as exc:
        print('BLOCKED: '+str(exc),file=sys.stderr); return 2
    return 0
if __name__=='__main__': raise SystemExit(main())
