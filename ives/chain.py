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

def verify(folder):
    folder=Path(folder).resolve(); manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    if not isinstance(manifest.get('artifacts'), dict) or not manifest['artifacts']:
        raise ValueError('missing artifacts')
    for name, expected in manifest['artifacts'].items():
        path=(folder/name).resolve()
        if not path.is_relative_to(folder) or not re.fullmatch(r'[0-9a-f]{64}', expected) or not path.is_file() or digest(path)!=expected:
            raise ValueError(f'missing, altered or invalid artifact: {name}')
    result=json.loads((folder/'assessment.json').read_text(encoding='utf-8'))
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
    geometry=input_file(base,d.get('geometry'),{'.step','.stp'}); document=input_file(base,d.get('document'),{'.txt'})
    text=document.read_text(encoding='utf-8');
    if not text.strip(): raise ValueError('empty technical document')
    identity=hashlib.sha256(raw+geometry.read_bytes()+document.read_bytes()).hexdigest()
    run_id=uuid.uuid4().hex; folder=Path(output).resolve()/run_id; folder.mkdir(parents=True, exist_ok=False)
    inp=folder/'inputs'; inp.mkdir(); shutil.copy2(dossier_path,inp/'dossier.json'); shutil.copy2(geometry,inp/'geometry.step'); shutil.copy2(document,inp/'technical.txt')
    write(folder/'normalized_case.json', {'schema':'ives-structural-case-v1','case_id':identity,'units':{'length':'mm','stress':'MPa','force':'N'},'dossier':d,'geometry_sha256':digest(inp/'geometry.step'),'document_sha256':digest(inp/'technical.txt')})
    write(folder/'extraction.json', {'document':'inputs/technical.txt','text':text,'method':'plain UTF-8 text only','limitations':['No automatic drawing interpretation or dimensional reconciliation.']})
    write(folder/'validation.json', {'status':'supported_structured_inputs','limitations':['Document statements are not automatically reconciled with CAD or structured data.','No material verification or physical validation.']})
    write(folder/'plan.json', {'route':'static_linear_3d','steps':['STEP import and tetrahedral mesh','linear tetrahedral FEM','force balance check','displacement comparison','evidence and report'],'excluded':['nonlinear','dynamic','fatigue','manufacturing']})
    commands=[('mesh',[sys.executable,str(ROOT/'cad/run_cad_mesh.py'),'--step',str(inp/'geometry.step'),'--output',str(folder/'cad'),'--mesh-mm',str(d['mesh_mm'])]),('fem',[sys.executable,str(ROOT/'structural/run_fem3d.py'),'--mesh',str(folder/'cad/mesh3d.msh'),'--out',str(folder/'fem'),'--young-mpa',str(material['young_mpa']),'--poisson',str(material['poisson']),'--force-n',str(load['force_n'])])]
    stages=[]
    try:
        for name,cmd in commands:
            p=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=180,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'})
            (folder/(name+'.log')).write_text(p.stdout+'\n'+p.stderr,encoding='utf-8'); stages.append({'stage':name,'command':cmd,'exit_code':p.returncode})
            if p.returncode: raise RuntimeError(f'{name} failed; see log')
        cad=json.loads((folder/'cad/summary.json').read_text()); fem=json.loads((folder/'fem/summary.json').read_text())
        if cad['nodes']!=fem['nodes'] or cad['tetrahedra']!=fem['tetrahedra'] or not all(math.isfinite(fem[k]) for k in ('max_displacement_mm','max_von_mises_mpa','force_balance_residual_n')): raise RuntimeError('mesh or numerical consistency failed')
        balance=fem['force_balance_residual_n'] < max(1e-6,.01*load['force_n'])
        if not balance: raise RuntimeError('force balance check failed')
        measured=fem['max_displacement_mm']; limit=req['max_displacement_mm']; outcome='below threshold' if measured<=limit else 'above threshold'
        versions={n:importlib.metadata.version(n) for n in ('gmsh','numpy','scipy')}
        revision=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,text=True,capture_output=True).stdout.strip() or 'unknown'
        dirty=bool(subprocess.run(['git','status','--porcelain'],cwd=ROOT,text=True,capture_output=True).stdout.strip())
        result={'case_id':identity,'run_id':run_id,'execution':'completed','stages':stages,'versions':versions,'source_revision':revision,'working_tree_dirty':dirty,'chain_source_sha256':digest(Path(__file__)),'mesh_sha256':digest(folder/'cad/mesh3d.msh'),'force_balance':'passed','numerical_verification':'limited sanity check only','physical_validation':'not performed','engineering_acceptance':'not assessed','requirement':{'metric':'maximum displacement','value_mm':measured,'limit_mm':limit,'comparison':outcome},'stress_mpa':fem['max_von_mises_mpa']}
        write(folder/'assessment.json',result)
        report=f'''# Báo cáo đánh giá kỹ thuật — {d['component_id']}\n\nMã trường hợp: {identity}\nMã lần chạy: {run_id}\n\nHồ sơ gồm STEP và tài liệu văn bản mẫu. Vật liệu {material['name']}, mô đun {material['young_mpa']} MPa, hệ số Poisson {material['poisson']}; lực {load['force_n']} N theo -Z tại mặt x_max; mặt x_min ngàm. Các thông số là giả thiết được khai báo trong hồ sơ.\n\nPhương pháp: Gmsh/OpenCASCADE nhập STEP và chia lưới; FEM đàn hồi tuyến tính tứ diện bốn nút bằng SciPy. Lưới có {cad['nodes']} nút và {cad['tetrahedra']} phần tử.\n\nChuyển vị lớn nhất: {measured:.9g} mm; ứng suất von Mises lớn nhất: {fem['max_von_mises_mpa']:.9g} MPa. Sai số cân bằng lực: {fem['force_balance_residual_n']:.3g} N. So với ngưỡng chuyển vị minh họa {limit} mm: {outcome}. Đây là so sánh số trong phạm vi mô hình, không phải chấp nhận thiết kế.\n\nChưa tự động đối chiếu kích thước từ tài liệu với CAD; chưa có kiểm tra hội tụ lưới, benchmark độc lập hay thử nghiệm vật lý. Chưa đánh giá mỏi, tải động, phi tuyến, công nghệ sản xuất hoặc độ bền thực tế. Không đủ bằng chứng kết luận an toàn hay phê duyệt sản xuất. Đề xuất kiểm tra điều kiện biên, tính chất vật liệu, hội tụ lưới và đối chiếu thí nghiệm trước khi sử dụng kết quả.\n'''
        (folder/'report_vi.md').write_text(report,encoding='utf-8')
        artifacts={str(p.relative_to(folder)):digest(p) for p in sorted(folder.rglob('*')) if p.is_file() and p.name!='manifest.json'}
        write(folder/'manifest.json',{'schema':'ives-evidence-v1','case_id':identity,'run_id':run_id,'artifacts':artifacts})
        verify(folder)
        return folder
    except Exception as exc:
        write(folder/'failure.json',{'case_id':identity,'run_id':run_id,'status':'failed','error':str(exc),'stages':stages})
        raise

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='action',required=True)
    run=sub.add_parser('run'); run.add_argument('dossier'); run.add_argument('--output',required=True)
    chk=sub.add_parser('verify'); chk.add_argument('run_directory')
    args=p.parse_args()
    try:
        print(execute(args.dossier,args.output) if args.action=='run' else json.dumps(verify(args.run_directory)))
    except (ValueError,KeyError,OSError,RuntimeError,subprocess.TimeoutExpired) as exc:
        print('BLOCKED: '+str(exc),file=sys.stderr); return 2
    return 0
if __name__=='__main__': raise SystemExit(main())
