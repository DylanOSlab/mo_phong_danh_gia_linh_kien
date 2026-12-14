"""Adapter to preserved 2D FEM and separate analytical Monte Carlo demo."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import uuid
from .core import registered_route

ROOT=Path(__file__).resolve().parents[1]
FIELDS={'length_mm':(20,300),'height_mm':(5,80),'thickness_mm':(1,30),'young_mpa':(100,200000),'poisson':(0,.489999),'force_n':(.1,1000),'limit_mpa':(.1,1000),'load_cov':(0,.25),'thickness_cov':(0,.1),'seed':(0,2**32-1)}
def execute_beam(dossier,output):
    p=Path(dossier).resolve(strict=True); raw=p.read_bytes(); d=json.loads(raw)
    if d.get('goal')!='beam_2d_uncertainty': raise ValueError('unsupported beam goal')
    for key,(lo,hi) in FIELDS.items():
        v=d.get(key)
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi or (key=='seed' and not isinstance(v,int)):
            raise ValueError('invalid or missing '+key)
    registered_route(d['goal']); run=uuid.uuid4().hex; case=hashlib.sha256(raw).hexdigest(); folder=Path(output).resolve()/run;folder.mkdir(parents=True)
    (folder/'dossier.json').write_bytes(raw)
    cmd=[sys.executable,str(ROOT/'demo/run_demo.py'),'--output',str(folder/'results')]
    for name in FIELDS: cmd.extend(['--'+name.replace('_','-'),str(d[name])])
    path=str(Path(sys.executable).absolute().parent)+os.pathsep+str(Path.home()/'.local/bin')+os.pathsep+os.environ.get('PATH','')
    try:
        p=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True,timeout=180,env={**os.environ,'PATH':path,'OPENBLAS_NUM_THREADS':'1'})
        (folder/'execution.log').write_text(p.stdout+'\n'+p.stderr,encoding='utf-8')
        if p.returncode: raise RuntimeError(f'beam solver failed with exit {p.returncode}')
        result=json.loads((folder/'results/results.json').read_text()); f=result['fem']; u=result['uncertainty']
        report=(f"# Đánh giá dầm mẫu 2D\n\nTrường hợp {case}; lần chạy {run}. Mô hình dầm phẳng: lực {d['force_n']} N, mô đun {d['young_mpa']} MPa. "
                f"Chuyển vị FEM lớn nhất {f['max_displacement_m']*1000:.8g} mm; ứng suất von Mises {f['max_von_mises_Pa']/1e6:.8g} MPa. "
                f"Monte Carlo {u['samples']} mẫu, seed {d['seed']}, độ biến thiên tải {d['load_cov']}, chiều dày {d['thickness_cov']}: "
                f"tỷ lệ ứng suất dầm giải tích vượt {d['limit_mpa']} MPa là {u['probability_exceeding_limit']:.6g}. "
                "Đây là ước lượng theo mô hình dầm giải tích, không phải xác suất hỏng của mô hình 3D. "
                "Chưa xác nhận vật lý, chưa xác lập hội tụ; không phê duyệt thiết kế.\n")
        (folder/'report_vi.md').write_text(report,encoding='utf-8')
        hashes={str(x.relative_to(folder)):hashlib.sha256(x.read_bytes()).hexdigest() for x in folder.rglob('*') if x.is_file()}
        (folder/'manifest.json').write_text(json.dumps({'schema':'ives-beam-evidence-v1','case_id':case,'run_id':run,'artifacts':hashes},indent=2))
        return folder
    except Exception as exc:
        (folder/'failure.json').write_text(json.dumps({'case_id':case,'run_id':run,'status':'failed','error':str(exc)},indent=2))
        raise


def verify_beam(folder,expected_case=None,expected_manifest=None):
    import re
    mpath=folder/'manifest.json'; m=json.loads(mpath.read_text()); items=m.get('artifacts',{})
    required={'dossier.json','execution.log','results/results.json','report_vi.md'}
    if not required.issubset(items): raise ValueError('missing beam artifacts')
    if expected_manifest and hashlib.sha256(mpath.read_bytes()).hexdigest()!=expected_manifest: raise ValueError('unexpected manifest digest')
    for name, h in items.items():
        p=(folder/name).resolve()
        if not p.is_relative_to(folder) or not isinstance(h,str) or not re.fullmatch(r'[a-f0-9]{64}',h) or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=h: raise ValueError('invalid beam artifact '+name)
    case=hashlib.sha256((folder/'dossier.json').read_bytes()).hexdigest()
    if case!=m.get('case_id') or (expected_case and case!=expected_case) or case not in (folder/'report_vi.md').read_text() or m['run_id'] not in (folder/'report_vi.md').read_text(): raise ValueError('beam identity mismatch')
    return {'integrity':'verified','case_id':case,'run_id':m['run_id']}
