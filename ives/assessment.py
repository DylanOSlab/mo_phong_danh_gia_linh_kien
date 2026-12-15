"""Common component assessment for the explicitly supported structural routes."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import shutil
import uuid
from .chain import execute as execute_3d, verify as verify_run, write, digest, input_file
from .beam import execute_beam

ROOT=Path(__file__).resolve().parents[1]

def number(v,lo,hi):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and lo<=v<=hi

def run(dossier,output):
    outer=Path(output).resolve()/uuid.uuid4().hex
    outer.mkdir(parents=True,exist_ok=False)
    status={'schema':'ives-component-assessment-v2','run_id':outer.name,'state':'VALIDATING','stages':[]}
    try:
        path=Path(dossier).resolve(strict=True)
        raw=path.read_bytes()
        if len(raw)>1000000: raise ValueError('dossier exceeds size limit')
        d=json.loads(raw); methods=d.get('analyses')
        if not isinstance(methods,list) or not methods or len(set(methods))!=len(methods) or 'structural_3d' not in methods or any(x not in ('structural_3d','beam_2d_uncertainty','thermal_1d') for x in methods):
            raise ValueError('analyses must include structural_3d; unsupported or duplicate method')
        if 'beam_2d_uncertainty' in methods:
            model=d.get('beam_model',{}); u=model.get('uncertainty',{})
            if model.get('applicability')!='rectangular_prismatic_solid': raise ValueError('beam applicability requires declared rectangular_prismatic_solid')
            for k,lo,hi in [('load_cov',0,.25),('thickness_cov',0,.1),('stress_limit_mpa',.1,1000)]:
                if not number(u.get(k),lo,hi): raise ValueError('invalid uncertainty '+k)
            if not isinstance(u.get('seed'),int) or isinstance(u['seed'],bool) or not 0<=u['seed']<=2**32-1: raise ValueError('invalid uncertainty seed')
            if not isinstance(u.get('source'),str) or not u['source'].strip(): raise ValueError('uncertainty source required')
        from .materials import reconcile as reconcile_material
        catalog_record=reconcile_material(d)
        if catalog_record is not None:write(outer/'material_reference.json',catalog_record)
        write(outer/'component_input.json',d)
        status['state']='RUNNING_3D';write(outer/'state.json',status)
        case3=execute_3d(path,outer/'structural')
        checked=verify_run(case3);status['structural_case_id']=checked['case_id'];status['case_id']=checked['case_id'];status['stages'].append({'name':'structural_3d','state':'COMPLETED','run_id':case3.name})
        cad=json.loads((case3/'cad/summary.json').read_text()); result=json.loads((case3/'assessment.json').read_text()); geom=json.loads((case3/'geometry_check.json').read_text())
        status['geometry']={'extent_mm':geom['cad_extent_mm'],'cad_volume_mm3':cad['cad_volume_mm3'],'solid_count':cad['solid_count']}
        status['scientific_decision']=result['requirement']['decision']
        from .geometry import inspect as inspect_geometry
        geometry_details=inspect_geometry(case3/'inputs/geometry.step',geom['cad_extent_mm'],cad['cad_volume_mm3'],d.get('geometry_screening_rule'))
        write(outer/'geometry_analysis.json',geometry_details)
        status['geometry']['surface_area_mm2']=geometry_details['surface_area_mm2']
        measurements=[]
        if 'measurement_csv' in d:
            from .metrology import assess_measurements
            mp=input_file(path.parent,d['measurement_csv'],{'.csv'})
            shutil.copy2(mp,outer/'measurements.csv')
            measurements=assess_measurements(outer/'measurements.csv',geom['declared_mm'],d['dimension_tolerance_mm'])
            write(outer/'measurement_assessment.json',{'schema':'ives-dimension-measurement-v1','units':'mm','items':measurements})
            status['measurement_status']='COMPARED'
            status['measurement_sha256']=digest(outer/'measurements.csv')
            status['case_id']=hashlib.sha256((status['structural_case_id']+':'+status['measurement_sha256']).encode()).hexdigest()
        else: status['measurement_status']='NOT_PROVIDED'
        try:
            from .fields import export_fields
            field_info=export_fields(case3/'cad/mesh3d.msh',case3/'fem/displacement.csv',case3/'fem/stress.csv',outer/'structural_fields.vtk')
            write(outer/'field_mapping.json',field_info)
            status['visualization']={'state':'CONNECTED','artifact':'structural_fields.vtk','scope':'nodal displacement mm and cell von Mises MPa'}
        except Exception as exc:
            status['visualization']={'state':'BLOCKED','error':str(exc)}
        beam=None
        if 'beam_2d_uncertainty' in methods:
            dims=geom['cad_extent_mm']; bounding_volume=math.prod(dims)
            if cad['solid_count']!=1 or abs(cad['cad_volume_mm3']-bounding_volume)>max(.001*bounding_volume,.01) or dims[0]/dims[2]<4 or dims[1]/dims[2]>.5:
                status['stages'].append({'name':'beam_2d_uncertainty','state':'BLOCKED','reason':'rectangular-solid, slenderness >=4, and width/height <=0.5 screening not met'})
            else:
                u=d['beam_model']['uncertainty'];m=d['material'];load=d['load']
                bd={'goal':'beam_2d_uncertainty','length_mm':dims[0],'height_mm':dims[2],'thickness_mm':dims[1],
                    'young_mpa':m['young_mpa'],'poisson':m['poisson'],'force_n':load['force_n'],'limit_mpa':u['stress_limit_mpa'],
                    'load_cov':u['load_cov'],'thickness_cov':u['thickness_cov'],'seed':u['seed']}
                write(outer/'derived_beam_dossier.json',bd)
                status['state']='RUNNING_2D_UNCERTAINTY';write(outer/'state.json',status)
                bp=execute_beam(outer/'derived_beam_dossier.json',outer/'beam');verify_run(bp)
                beam=json.loads((bp/'results/results.json').read_text());status['stages'].append({'name':'beam_2d_uncertainty','state':'COMPLETED','run_id':bp.name,'applicability':'rectangular box volume/extent screening; thin beam approximation not verified'})
        else: status['stages'].append({'name':'beam_2d_uncertainty','state':'NOT_REQUESTED','reason':'not selected by dossier'})
        thermal=None
        if 'thermal_1d' in methods:
            dims=geom['cad_extent_mm'];bounding_volume=math.prod(dims)
            if cad['solid_count']!=1 or abs(cad['cad_volume_mm3']-bounding_volume)>max(.001*bounding_volume,.01):
                status['stages'].append({'name':'thermal_1d','state':'BLOCKED','reason':'rectangular uniform bar screening not met'})
            else:
                from .thermal import solve as solve_thermal
                try:
                    thermal=solve_thermal(dims,d.get('thermal'))
                    write(outer/'thermal_assessment.json',thermal)
                    status['stages'].append({'name':'thermal_1d','state':'COMPLETED','artifact':'thermal_assessment.json','scope':'independent steady 1D conduction'})
                except (ValueError,ArithmeticError) as exc:
                    status['stages'].append({'name':'thermal_1d','state':'BLOCKED','reason':str(exc)})
        from .intelligence import insights
        source_path='structural/'+case3.name+'/assessment.json'
        findings=insights(result,measurements,geometry_details,source_path);write(outer/'insights.json',findings)
        status['state']='COMPLETED_WITH_LIMITATIONS' if any(stage['state']=='BLOCKED' for stage in status['stages']) else 'COMPLETED';status['physical_validation']='NOT_PERFORMED';status['engineering_acceptance']='NOT_ASSESSED'
        git=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,text=True,capture_output=True);status['source_revision']=git.stdout.strip() or 'unknown'
        status['working_tree_dirty']=bool(subprocess.run(['git','status','--porcelain'],cwd=ROOT,text=True,capture_output=True).stdout.strip())
        write(outer/'assessment.json',status)
        line='Mô hình dầm 2D không được chọn hoặc bị chặn do điều kiện áp dụng; xem trạng thái từng bước.'
        if beam:
            f=beam['fem'];u=beam['uncertainty']
            line=(f"Dầm 2D cùng kích thước, vật liệu và lực: chuyển vị {f['max_displacement_m']*1000:.6g} mm, ứng suất {f['max_von_mises_Pa']/1e6:.6g} MPa. "
                  f"Monte Carlo mô hình dầm giải tích ({u['samples']} mẫu, seed {u['seed']}) có tỷ lệ vượt ngưỡng {u['probability_exceeding_limit']:.6g}; không phải xác suất hỏng 3D. "
                  "Hình học và điều kiện tải được đối chiếu theo phạm vi mô hình; mặt phẳng 2D giả định ứng suất phẳng và không tương đương chính xác 3D.")
        thermal_text='Không yêu cầu phân tích nhiệt 1D hoặc phương pháp bị chặn.'
        if thermal:
            thermal_text=(f"Dẫn nhiệt 1D ổn định, hai đầu {thermal['boundary_temperature_c']} °C, hệ số {thermal['conductivity_w_mk']} W/(m·K): "
                          f"dòng nhiệt {thermal['heat_flow_w']:.6g} W. So sánh giải tích số: {thermal['numerical_verification']}; "
                          "giả thiết thành bên cách nhiệt, không sinh nhiệt, không tiếp xúc hay chuyển tiếp; chưa xác nhận vật lý.")
        suggestions='; '.join(x['recommendation_vi'] for x in findings['findings'])
        rule_text='Chưa khai báo quy tắc sàng lọc hình học.' if 'rule' not in geometry_details else f"Sàng lọc hình học (không mô phỏng sản xuất): {geometry_details['rule']}."
        measurement_text='Không có dữ liệu đo.' if not measurements else 'So sánh số đo với dung sai khai báo: '+ '; '.join(f"{m['axis']}: {m['measured_mm']} ± {m['uncertainty_mm']} mm — {m['comparison']}" for m in measurements)+'. Chưa xác thực hiệu chuẩn; không là chứng nhận phù hợp.'
        report=(f"# Đánh giá kỹ thuật — {d['component_id']}\n\nTrường hợp: {status['case_id']}\nLần chạy: {outer.name}\n\n"
                f"Kích thước bao CAD: {geom['cad_extent_mm']} mm; thể tích {cad['cad_volume_mm3']:.6g} mm³; diện tích bề mặt {geometry_details['surface_area_mm2']:.6g} mm². "
                f"Vật liệu {d['material']['name']}, E={d['material']['young_mpa']} MPa, Poisson={d['material']['poisson']}; lực {d['load']['force_n']} N theo -Z, mặt x_min ngàm. "
                "Đây là đầu vào và giả thiết do hồ sơ cung cấp, chưa xác minh vật liệu thực.\n\n"
                f"FEM 3D: chuyển vị cực đại {result['requirement']['value_mm']:.6g} mm; ứng suất {result['stress_mpa']:.6g} MPa. "
                f"Ngưỡng chuyển vị {result['requirement']['limit_mm']} mm; so sánh số {result['requirement']['raw_comparison']}, quyết định KHÔNG XÁC ĐỊNH: chưa có bằng chứng hội tụ phù hợp.\n\n{measurement_text}\n\n{rule_text}\n\n{line}\n\n{thermal_text}\n\n"
                f"Chưa xác nhận vật lý, độ bền mỏi, tải động, phi tuyến, công nghệ sản xuất hay chấp nhận thiết kế. Đề xuất nghiên cứu: {suggestions} Manifest không ký; kiểm tra hash không chứng minh nguồn gốc.\n")
        (outer/'report_vi.md').write_text(report,encoding='utf-8');write(outer/'state.json',status)
        hashes={str(p.relative_to(outer)):digest(p) for p in sorted(outer.rglob('*')) if p.is_file() and p!=outer/'manifest.json'}
        write(outer/'manifest.json',{'schema':'ives-component-evidence-v2','case_id':status['case_id'],'run_id':outer.name,'artifacts':hashes})
        verify(outer)
        return outer
    except Exception as exc:
        status['state']='BLOCKED';status['error']=str(exc);write(outer/'failure.json',status)
        raise

def verify(folder,expected_case=None,expected_manifest=None):
    folder=Path(folder).resolve(strict=True); manifest=folder/'manifest.json';m=json.loads(manifest.read_text());items=m.get('artifacts',{})
    required={'component_input.json','assessment.json','report_vi.md','state.json'}
    if m.get('schema') not in ('ives-component-evidence-v1','ives-component-evidence-v2') or not isinstance(items,dict) or not required.issubset(items): raise ValueError('invalid or incomplete component evidence')
    if expected_manifest and digest(manifest)!=expected_manifest: raise ValueError('unexpected manifest digest')
    for n,h in items.items():
        if not isinstance(n,str) or not isinstance(h,str) or not re.fullmatch('[0-9a-f]{64}',h): raise ValueError('invalid evidence entry')
        p=(folder/n).resolve()
        if not p.is_relative_to(folder) or not p.is_file() or digest(p)!=h: raise ValueError('missing or altered evidence '+n)
    a=json.loads((folder/'assessment.json').read_text());report=(folder/'report_vi.md').read_text()
    if a.get('case_id')!=m.get('case_id') or a.get('run_id')!=m.get('run_id') or m['case_id'] not in report or m['run_id'] not in report or (expected_case and expected_case!=m['case_id']): raise ValueError('component identity mismatch')
    if json.loads((folder/'state.json').read_text())!=a:raise ValueError('component state mismatch')
    d=json.loads((folder/'component_input.json').read_text())
    if d.get('material',{}).get('catalog_id') is not None:
        from .materials import reconcile as reconcile_material
        if 'material_reference.json' not in items or json.loads((folder/'material_reference.json').read_text())!=reconcile_material(d):raise ValueError('material reference mismatch')
    stage_names=[x.get('name') for x in a.get('stages',[]) if x.get('state')=='COMPLETED']
    if not stage_names or stage_names[0]!='structural_3d' or len(stage_names)!=len(set(stage_names)): raise ValueError('invalid component plan')
    geometry_reference=None
    for stage in a['stages']:
        if stage['state']=='COMPLETED':
            if stage['name']=='thermal_1d':
                if stage.get('artifact')!='thermal_assessment.json' or 'thermal_assessment.json' not in items or geometry_reference is None:raise ValueError('thermal artifact missing')
                from .thermal import solve as solve_thermal
                dim=geometry_reference['cad_extent_mm'];box=math.prod(dim)
                if cad_reference['solid_count']!=1 or abs(cad_reference['cad_volume_mm3']-box)>max(.001*box,.01):raise ValueError('thermal geometry scope mismatch')
                if json.loads((folder/'thermal_assessment.json').read_text())!=solve_thermal(dim,d.get('thermal')):raise ValueError('thermal calculation mismatch')
                if f"dòng nhiệt {solve_thermal(dim,d.get('thermal'))['heat_flow_w']:.6g} W" not in report:raise ValueError('report thermal metric mismatch')
                continue
            if stage['name'] not in ('structural_3d','beam_2d_uncertainty') or not re.fullmatch('[0-9a-f]{32}',stage['run_id']): raise ValueError('invalid stage identity')
            parent='structural' if stage['name']=='structural_3d' else 'beam'
            prefix=parent+'/'+stage['run_id']+'/'
            if prefix+'manifest.json' not in items: raise ValueError('nested manifest omitted')
            nested=verify_run(folder/parent/stage['run_id'])
            if parent=='structural':
                norm=json.loads((folder/prefix/'normalized_case.json').read_text())
                expected_structural=a.get('structural_case_id',m['case_id'])
                if nested['case_id']!=expected_structural or norm['dossier']!=d: raise ValueError('structural case mismatch')
                expected_parent=hashlib.sha256((expected_structural+':'+digest(folder/'measurements.csv')).encode()).hexdigest() if 'measurement_csv' in d else expected_structural
                if expected_parent!=m['case_id']:raise ValueError('component input identity mismatch')
                geometry_reference=json.loads((folder/prefix/'geometry_check.json').read_text());cad_reference=json.loads((folder/prefix/'cad/summary.json').read_text());child_result=json.loads((folder/prefix/'assessment.json').read_text())
                expected_geometry={'extent_mm':geometry_reference['cad_extent_mm'],'cad_volume_mm3':cad_reference['cad_volume_mm3'],'solid_count':cad_reference['solid_count']}
                if m.get('schema')=='ives-component-evidence-v2':
                    if 'geometry_analysis.json' not in items:raise ValueError('geometry analysis omitted')
                    geometry_analysis=json.loads((folder/'geometry_analysis.json').read_text());expected_geometry['surface_area_mm2']=geometry_analysis['surface_area_mm2']
                    from .geometry import inspect as inspect_geometry
                    actual_geometry=inspect_geometry(folder/prefix/'inputs/geometry.step',geometry_reference['cad_extent_mm'],cad_reference['cad_volume_mm3'],d.get('geometry_screening_rule'))
                    if geometry_analysis!=actual_geometry:raise ValueError('geometry analysis mismatch')
                    if not math.isclose(geometry_analysis['volume_mm3'],cad_reference['cad_volume_mm3'],rel_tol=1e-6,abs_tol=1e-6):raise ValueError('geometry volume mismatch')
                if a['geometry']!=expected_geometry or a['scientific_decision']!=child_result['requirement']['decision']:raise ValueError('parent geometry or decision mismatch')
                expected_text=f"FEM 3D: chuyển vị cực đại {child_result['requirement']['value_mm']:.6g} mm; ứng suất {child_result['stress_mpa']:.6g} MPa."
                if expected_text not in report:raise ValueError('report structural metric mismatch')
            else:
                if 'derived_beam_dossier.json' not in items: raise ValueError('beam input omitted')
                bd=json.loads((folder/prefix/'dossier.json').read_text()); derived=json.loads((folder/'derived_beam_dossier.json').read_text())
                g=a['geometry']['extent_mm'];u=d['beam_model']['uncertainty']; expected={'goal':'beam_2d_uncertainty','length_mm':g[0],'height_mm':g[2],'thickness_mm':g[1],'force_n':d['load']['force_n'],'young_mpa':d['material']['young_mpa'],'poisson':d['material']['poisson'],'limit_mpa':u['stress_limit_mpa'],'load_cov':u['load_cov'],'thickness_cov':u['thickness_cov'],'seed':u['seed']}
                if bd!=derived or bd!=expected: raise ValueError('beam inputs mismatch')
                br=json.loads((folder/prefix/'results/results.json').read_text());bi=br['input'];bu=br['uncertainty']
                if not all(math.isclose(bi[k],v,rel_tol=1e-12,abs_tol=1e-12) for k,v in {'length_m':bd['length_mm']/1000,'height_m':bd['height_mm']/1000,'thickness_m':bd['thickness_mm']/1000,'E_Pa':bd['young_mpa']*1e6,'nu':bd['poisson'],'load_N':-bd['force_n'],'limit_MPa':bd['limit_mpa']}.items()) or bu.get('seed')!=bd['seed'] or bu.get('load_cov')!=bd['load_cov'] or bu.get('thickness_cov')!=bd['thickness_cov']:raise ValueError('beam solver parameter mismatch')
                if f"chuyển vị {br['fem']['max_displacement_m']*1000:.6g} mm, ứng suất {br['fem']['max_von_mises_Pa']/1e6:.6g} MPa" not in report:raise ValueError('report beam metric mismatch')
    if 'measurement_csv' in d:
        from .metrology import assess_measurements
        if not {'measurements.csv','measurement_assessment.json'}.issubset(items) or not geometry_reference:raise ValueError('missing measurement evidence')
        expected_measurements=assess_measurements(folder/'measurements.csv',geometry_reference['declared_mm'],d['dimension_tolerance_mm'])
        if json.loads((folder/'measurement_assessment.json').read_text()).get('items')!=expected_measurements:raise ValueError('measurement assessment mismatch')
    if m.get('schema')=='ives-component-evidence-v2':
        from .intelligence import insights
        if 'insights.json' not in items:raise ValueError('missing insights')
        current_measurements=json.loads((folder/'measurement_assessment.json').read_text())['items'] if 'measurement_csv' in d else []
        expected_insights=insights(child_result,current_measurements,geometry_analysis,'structural/'+a['stages'][0]['run_id']+'/assessment.json')
        if json.loads((folder/'insights.json').read_text())!=expected_insights:raise ValueError('insights mismatch')
    thermal_status=[s for s in a['stages'] if s.get('name')=='thermal_1d']
    if 'thermal_1d' in d['analyses'] and (len(thermal_status)!=1 or thermal_status[0]['state'] not in ('COMPLETED','BLOCKED')):raise ValueError('thermal stage status mismatch')
    if 'thermal_1d' not in d['analyses'] and thermal_status:raise ValueError('unexpected thermal stage')
    beam_status=[s for s in a['stages'] if s.get('name')=='beam_2d_uncertainty']
    if len(beam_status)!=1 or ('beam_2d_uncertainty' in d['analyses'] and beam_status[0]['state'] not in ('COMPLETED','BLOCKED')) or ('beam_2d_uncertainty' not in d['analyses'] and beam_status[0]['state']!='NOT_REQUESTED'):raise ValueError('requested method status mismatch')
    return {'integrity':'verified','case_id':m['case_id'],'run_id':m['run_id']}
