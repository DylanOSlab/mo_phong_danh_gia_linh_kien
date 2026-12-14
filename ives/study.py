"""Bounded sequential study using the component assessment service."""
import csv
import json
from pathlib import Path
import re
import uuid
from .assessment import run as assess, verify as verify_assessment
from .chain import digest, write

def run(study_file,output):
    source=Path(study_file).resolve(strict=True); spec=json.loads(source.read_text()); cases=spec.get('cases')
    if not isinstance(cases,list) or not 1<=len(cases)<=10 or not all(isinstance(x,str) for x in cases): raise ValueError('study requires 1 to 10 dossier paths')
    base=source.parent; inputs=[]
    for n in cases:
        p=(base/n).resolve(strict=True)
        if not p.is_relative_to(base) or not p.is_file(): raise ValueError('study dossier must be within study directory')
        inputs.append(p)
    root=Path(output).resolve()/uuid.uuid4().hex;root.mkdir(parents=True);write(root/'study_input.json',spec);rows=[]
    for n,p in zip(cases,inputs):
        try:
            case=assess(p,root/'cases'); verified=verify_assessment(case)
            a=json.loads((case/'assessment.json').read_text()); stage=a['stages'][0];v=json.loads((case/'structural'/stage['run_id']/'assessment.json').read_text())
            rows.append({'input':n,'status':'completed','case_id':verified['case_id'],'run_id':case.name,'displacement_mm':v['requirement']['value_mm'],'decision':v['requirement']['decision']})
        except (ValueError,KeyError,OSError,RuntimeError) as exc: rows.append({'input':n,'status':'blocked','error':str(exc)})
    write(root/'results.json',{'schema':'ives-study-v1','run_id':root.name,'cases':rows})
    with (root/'results.csv').open('w',newline='') as f:
        fields=['input','status','case_id','run_id','displacement_mm','decision','error']; w=csv.DictWriter(f,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
    hashes={str(p.relative_to(root)):digest(p) for p in sorted(root.rglob('*')) if p.is_file() and p!=root/'manifest.json'}
    write(root/'manifest.json',{'schema':'ives-study-evidence-v1','run_id':root.name,'artifacts':hashes})
    return root

def verify(folder,expected_manifest=None):
    folder=Path(folder).resolve();p=folder/'manifest.json';m=json.loads(p.read_text());items=m.get('artifacts',{})
    if m.get('schema')!='ives-study-evidence-v1' or not {'study_input.json','results.json','results.csv'}.issubset(items):raise ValueError('invalid study manifest')
    if expected_manifest and digest(p)!=expected_manifest:raise ValueError('unexpected manifest digest')
    for n,h in items.items():
        p=(folder/n).resolve()
        if not p.is_relative_to(folder) or not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h) or not p.is_file() or digest(p)!=h:raise ValueError('invalid study artifact: '+n)
    result=json.loads((folder/'results.json').read_text())
    if result['run_id']!=m['run_id']:raise ValueError('study identity mismatch')
    spec=json.loads((folder/'study_input.json').read_text())
    if [x.get('input') for x in result['cases']]!=spec.get('cases'): raise ValueError('study input/row mismatch')
    for row in result['cases']:
        if row['status']=='completed':
            p=folder/'cases'/row['run_id']; key='cases/'+row['run_id']+'/manifest.json'
            if key not in items:raise ValueError('case manifest omitted')
            verify_assessment(p,expected_case=row['case_id'])
            case=json.loads((p/'assessment.json').read_text());child=p/'structural'/case['stages'][0]['run_id'];assessment=json.loads((child/'assessment.json').read_text())
            if row['displacement_mm']!=assessment['requirement']['value_mm'] or row['decision']!=assessment['requirement']['decision']:raise ValueError('study result does not match child')
    return {'integrity':'verified','run_id':m['run_id']}
