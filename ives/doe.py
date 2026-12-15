"""A bounded 2x2 factorial load/modulus experiment on one component."""
import csv,itertools,json,math,re,shutil,uuid
from pathlib import Path
from .chain import input_file,digest,write
from .study import run as run_study, verify as verify_study

def run(dossier,protocol_path,output):
    src=Path(dossier).resolve(strict=True);d=json.loads(src.read_text());p=json.loads(Path(protocol_path).read_text())
    forces=p.get('force_n');moduli=p.get('young_mpa')
    def values(v,lo,hi):return isinstance(v,list) and len(v)==2 and all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and lo<=x<=hi for x in v) and v[0]<v[1]
    if not values(forces,.1,1000) or not values(moduli,100,200000) or p.get('design')!='factorial_2x2':raise ValueError('expected sorted two-value force and modulus levels')
    paths=[input_file(src.parent,d['geometry'],{'.step','.stp'}),input_file(src.parent,d['document'],{'.pdf','.txt'})]
    if 'measurement_csv' in d:paths.append(input_file(src.parent,d['measurement_csv'],{'.csv'}))
    root=Path(output).resolve()/uuid.uuid4().hex;root.mkdir(parents=True);write(root/'protocol.json',p);cases=[]
    try:
        for i,(force,modulus) in enumerate(itertools.product(forces,moduli)):
            here=root/'inputs'/str(i);here.mkdir(parents=True)
            for x in paths:shutil.copy2(x,here/x.name)
            child=json.loads(json.dumps(d));child['load']['force_n']=force;child['material']['young_mpa']=modulus
            # A document explicitly declaring load/material would conflict with changed cases; block instead of editing evidence.
            write(here/'dossier.json',child);cases.append('inputs/'+str(i)+'/dossier.json')
        write(root/'study.json',{'cases':cases});study=run_study(root/'study.json',root/'study');verify_study(study)
        rows=json.loads((study/'results.json').read_text())['cases'];records=[]
        for i,row in enumerate(rows):
            force,modulus=list(itertools.product(forces,moduli))[i];records.append({'force_n':force,'young_mpa':modulus,**row})
        complete=all(r['status']=='completed' for r in records);summary={'schema':'ives-doe-v1','run_id':root.name,'study_id':study.name,'records':records,'status':'completed' if complete else 'partial','interpretation':'screening only; no convergence or optimality claim'}
        if complete:
            y=[r['displacement_mm'] for r in records];summary['effects_mm']={'force_high_minus_low':(y[2]+y[3]-y[0]-y[1])/2,'young_high_minus_low':(y[1]+y[3]-y[0]-y[2])/2}
        write(root/'results.json',summary)
        with (root/'results.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=['force_n','young_mpa','status','case_id','run_id','displacement_mm','decision','error','input'],lineterminator='\n');w.writeheader();w.writerows(records)
        files={str(x.relative_to(root)):digest(x) for x in root.rglob('*') if x.is_file() and x!=root/'manifest.json'};write(root/'manifest.json',{'schema':'ives-doe-evidence-v1','run_id':root.name,'artifacts':files})
        return root
    except Exception as exc:write(root/'failure.json',{'status':'blocked','error':str(exc)});raise

def verify(folder,expected_manifest=None):
    root=Path(folder).resolve(strict=True);p=root/'manifest.json';m=json.loads(p.read_text());items=m.get('artifacts',{})
    if m.get('schema')!='ives-doe-evidence-v1' or not {'protocol.json','study.json','results.json','results.csv'}.issubset(items):raise ValueError('invalid DOE manifest')
    if expected_manifest and digest(p)!=expected_manifest:raise ValueError('manifest mismatch')
    for n,h in items.items():
        path=(root/n).resolve()
        if not path.is_relative_to(root) or not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h) or not path.is_file() or digest(path)!=h:raise ValueError('invalid DOE artifact '+n)
    r=json.loads((root/'results.json').read_text());sid=r['study_id'];key='study/'+sid+'/manifest.json'
    if r['run_id']!=m['run_id'] or not re.fullmatch('[a-f0-9]{32}',sid) or key not in items:raise ValueError('DOE lineage mismatch')
    verify_study(root/'study'/sid)
    original=json.loads((root/'study'/sid/'results.json').read_text())['cases']
    if len(original)!=len(r['records']) or any(any(rec.get(k)!=v for k,v in row.items()) for rec,row in zip(r['records'],original)):raise ValueError('DOE study rows mismatch')
    protocol=json.loads((root/'protocol.json').read_text());combos=list(itertools.product(protocol['force_n'],protocol['young_mpa']))
    if len(combos)!=len(r['records']):raise ValueError('DOE levels mismatch')
    for rec,(force,modulus) in zip(r['records'],combos):
        if rec['force_n']!=force or rec['young_mpa']!=modulus:raise ValueError('DOE parameters mismatch')
        if rec['status']=='completed':
            case=json.loads((root/'study'/sid/'cases'/rec['run_id']/'component_input.json').read_text())
            if case['load']['force_n']!=force or case['material']['young_mpa']!=modulus:raise ValueError('DOE child input mismatch')
    if all(x['status']=='completed' for x in r['records']):
        y=[x['displacement_mm'] for x in r['records']]; effects={'force_high_minus_low':(y[2]+y[3]-y[0]-y[1])/2,'young_high_minus_low':(y[1]+y[3]-y[0]-y[2])/2}
        if r.get('effects_mm')!=effects:raise ValueError('DOE effect mismatch')
    return {'integrity':'verified','run_id':m['run_id']}
