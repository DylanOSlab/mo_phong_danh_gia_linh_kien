"""Common component assessment for the explicitly supported structural routes."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import uuid
from .chain import execute as execute_3d, verify as verify_run, write, digest
from .beam import execute_beam

ROOT=Path(__file__).resolve().parents[1]

def number(v,lo,hi):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and lo<=v<=hi

def run(dossier,output):
    outer=Path(output).resolve()/uuid.uuid4().hex
    outer.mkdir(parents=True,exist_ok=False)
    status={'schema':'ives-component-assessment-v1','run_id':outer.name,'state':'VALIDATING','stages':[]}
    try:
        path=Path(dossier).resolve(strict=True)
        raw=path.read_bytes()
        if len(raw)>1000000: raise ValueError('dossier exceeds size limit')
        d=json.loads(raw); methods=d.get('analyses')
        if not isinstance(methods,list) or not methods or len(set(methods))!=len(methods) or 'structural_3d' not in methods or any(x not in ('structural_3d','beam_2d_uncertainty') for x in methods):
            raise ValueError('analyses must include structural_3d; unsupported or duplicate method')
        if 'beam_2d_uncertainty' in methods:
            model=d.get('beam_model',{}); u=model.get('uncertainty',{})
            if model.get('applicability')!='rectangular_prismatic_solid': raise ValueError('beam applicability requires declared rectangular_prismatic_solid')
            for k,lo,hi in [('load_cov',0,.25),('thickness_cov',0,.1),('stress_limit_mpa',.1,1000)]:
                if not number(u.get(k),lo,hi): raise ValueError('invalid uncertainty '+k)
            if not isinstance(u.get('seed'),int) or isinstance(u['seed'],bool) or not 0<=u['seed']<=2**32-1: raise ValueError('invalid uncertainty seed')
            if not isinstance(u.get('source'),str) or not u['source'].strip(): raise ValueError('uncertainty source required')
        write(outer/'component_input.json',d)
        status['state']='RUNNING_3D';write(outer/'state.json',status)
        case3=execute_3d(path,outer/'structural')
        checked=verify_run(case3);status['case_id']=checked['case_id'];status['stages'].append({'name':'structural_3d','state':'COMPLETED','run_id':case3.name})
        cad=json.loads((case3/'cad/summary.json').read_text()); result=json.loads((case3/'assessment.json').read_text()); geom=json.loads((case3/'geometry_check.json').read_text())
        status['geometry']={'extent_mm':geom['cad_extent_mm'],'cad_volume_mm3':cad['cad_volume_mm3'],'solid_count':cad['solid_count']}
        status['scientific_decision']=result['requirement']['decision']
        try:
            import gmsh
            gmsh.initialize()
            try:
                gmsh.option.setNumber('General.Terminal',0)
                gmsh.open(str(case3/'cad/mesh3d.msh'))
                gmsh.write(str(outer/'geometry_mesh.vtk'))
            finally: gmsh.finalize()
            status['visualization']={'state':'CONNECTED','artifact':'geometry_mesh.vtk','scope':'mesh only; no displacement or stress fields'}
        except Exception as exc:
            status['visualization']={'state':'BLOCKED','error':str(exc)}
        beam=None
        if 'beam_2d_uncertainty' in methods:
            dims=geom['cad_extent_mm']; bounding_volume=math.prod(dims)
            if cad['solid_count']!=1 or abs(cad['cad_volume_mm3']-bounding_volume)>max(.001*bounding_volume,.01):
                raise ValueError('beam model blocked: CAD volume is inconsistent with rectangular bounding volume')
            u=d['beam_model']['uncertainty'];m=d['material'];load=d['load']
            bd={'goal':'beam_2d_uncertainty','length_mm':dims[0],'height_mm':dims[2],'thickness_mm':dims[1],
                'young_mpa':m['young_mpa'],'poisson':m['poisson'],'force_n':load['force_n'],'limit_mpa':u['stress_limit_mpa'],
                'load_cov':u['load_cov'],'thickness_cov':u['thickness_cov'],'seed':u['seed']}
            write(outer/'derived_beam_dossier.json',bd)
            status['state']='RUNNING_2D_UNCERTAINTY';write(outer/'state.json',status)
            bp=execute_beam(outer/'derived_beam_dossier.json',outer/'beam');verify_run(bp)
            beam=json.loads((bp/'results/results.json').read_text());status['stages'].append({'name':'beam_2d_uncertainty','state':'COMPLETED','run_id':bp.name,'applicability':'rectangular box volume/extent screening; thin beam approximation not verified'})
        else: status['stages'].append({'name':'beam_2d_uncertainty','state':'NOT_REQUESTED','reason':'not selected by dossier'})
        status['state']='COMPLETED';status['physical_validation']='NOT_PERFORMED';status['engineering_acceptance']='NOT_ASSESSED'
        git=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,text=True,capture_output=True);status['source_revision']=git.stdout.strip() or 'unknown'
        status['working_tree_dirty']=bool(subprocess.run(['git','status','--porcelain'],cwd=ROOT,text=True,capture_output=True).stdout.strip())
        write(outer/'assessment.json',status)
        line='Không yêu cầu mô hình dầm 2D.'
        if beam:
            f=beam['fem'];u=beam['uncertainty']
            line=(f"Dầm 2D cùng kích thước, vật liệu và lực: chuyển vị {f['max_displacement_m']*1000:.6g} mm, ứng suất {f['max_von_mises_Pa']/1e6:.6g} MPa. "
                  f"Monte Carlo mô hình dầm giải tích ({u['samples']} mẫu, seed {u['seed']}) có tỷ lệ vượt ngưỡng {u['probability_exceeding_limit']:.6g}; không phải xác suất hỏng 3D. "
                  "Hình học và điều kiện tải được đối chiếu theo phạm vi mô hình; mặt phẳng 2D giả định ứng suất phẳng và không tương đương chính xác 3D.")
        report=(f"# Đánh giá kỹ thuật — {d['component_id']}\n\nTrường hợp: {status['case_id']}\nLần chạy: {outer.name}\n\n"
                f"Kích thước bao CAD: {geom['cad_extent_mm']} mm; thể tích {cad['cad_volume_mm3']:.6g} mm³. "
                f"Vật liệu {d['material']['name']}, E={d['material']['young_mpa']} MPa, Poisson={d['material']['poisson']}; lực {d['load']['force_n']} N theo -Z, mặt x_min ngàm. "
                "Đây là đầu vào và giả thiết do hồ sơ cung cấp, chưa xác minh vật liệu thực.\n\n"
                f"FEM 3D: chuyển vị cực đại {result['requirement']['value_mm']:.6g} mm; ứng suất {result['stress_mpa']:.6g} MPa. "
                f"Ngưỡng chuyển vị {result['requirement']['limit_mm']} mm; so sánh số {result['requirement']['raw_comparison']}, quyết định KHÔNG XÁC ĐỊNH: chưa có bằng chứng hội tụ phù hợp.\n\n{line}\n\n"
                "Chưa xác nhận vật lý, độ bền mỏi, tải động, phi tuyến, công nghệ sản xuất hay chấp nhận thiết kế. Cần kiểm tra điều kiện biên, tải, hội tụ lưới và thí nghiệm trước khi dùng ra quyết định. Manifest không ký; kiểm tra hash không chứng minh nguồn gốc.\n")
        (outer/'report_vi.md').write_text(report,encoding='utf-8');write(outer/'state.json',status)
        hashes={str(p.relative_to(outer)):digest(p) for p in sorted(outer.rglob('*')) if p.is_file() and p!=outer/'manifest.json'}
        write(outer/'manifest.json',{'schema':'ives-component-evidence-v1','case_id':status['case_id'],'run_id':outer.name,'artifacts':hashes})
        verify(outer)
        return outer
    except Exception as exc:
        status['state']='BLOCKED';status['error']=str(exc);write(outer/'failure.json',status)
        raise

def verify(folder,expected_case=None,expected_manifest=None):
    folder=Path(folder).resolve(strict=True); manifest=folder/'manifest.json';m=json.loads(manifest.read_text());items=m.get('artifacts',{})
    required={'component_input.json','assessment.json','report_vi.md','state.json'}
    if m.get('schema')!='ives-component-evidence-v1' or not isinstance(items,dict) or not required.issubset(items): raise ValueError('invalid or incomplete component evidence')
    if expected_manifest and digest(manifest)!=expected_manifest: raise ValueError('unexpected manifest digest')
    for n,h in items.items():
        if not isinstance(n,str) or not isinstance(h,str) or not re.fullmatch('[0-9a-f]{64}',h): raise ValueError('invalid evidence entry')
        p=(folder/n).resolve()
        if not p.is_relative_to(folder) or not p.is_file() or digest(p)!=h: raise ValueError('missing or altered evidence '+n)
    a=json.loads((folder/'assessment.json').read_text());report=(folder/'report_vi.md').read_text()
    if a.get('case_id')!=m.get('case_id') or a.get('run_id')!=m.get('run_id') or m['case_id'] not in report or m['run_id'] not in report or (expected_case and expected_case!=m['case_id']): raise ValueError('component identity mismatch')
    d=json.loads((folder/'component_input.json').read_text())
    stage_names=[x.get('name') for x in a.get('stages',[]) if x.get('state')=='COMPLETED']
    if not stage_names or stage_names[0]!='structural_3d' or len(stage_names)!=len(set(stage_names)): raise ValueError('invalid component plan')
    for stage in a['stages']:
        if stage['state']=='COMPLETED':
            if stage['name'] not in ('structural_3d','beam_2d_uncertainty') or not re.fullmatch('[0-9a-f]{32}',stage['run_id']): raise ValueError('invalid stage identity')
            parent='structural' if stage['name']=='structural_3d' else 'beam'
            prefix=parent+'/'+stage['run_id']+'/'
            if prefix+'manifest.json' not in items: raise ValueError('nested manifest omitted')
            nested=verify_run(folder/parent/stage['run_id'])
            if parent=='structural':
                norm=json.loads((folder/prefix/'normalized_case.json').read_text())
                if nested['case_id']!=m['case_id'] or norm['dossier']!=d: raise ValueError('structural case mismatch')
            else:
                if 'derived_beam_dossier.json' not in items: raise ValueError('beam input omitted')
                bd=json.loads((folder/prefix/'dossier.json').read_text()); derived=json.loads((folder/'derived_beam_dossier.json').read_text())
                if bd!=derived or bd['force_n']!=d['load']['force_n'] or bd['young_mpa']!=d['material']['young_mpa'] or bd['poisson']!=d['material']['poisson']: raise ValueError('beam inputs mismatch')
    if ('beam_2d_uncertainty' in d['analyses']) != ('beam_2d_uncertainty' in stage_names): raise ValueError('requested method missing')
    return {'integrity':'verified','case_id':m['case_id'],'run_id':m['run_id']}
