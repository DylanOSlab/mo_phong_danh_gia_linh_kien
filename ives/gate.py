"""Evidence-conditioned numerical comparison, restricted to supported scoped metric."""
import math,re
from pathlib import Path
from .independent_study import verify
import json

def evaluate(verification,metric,mean_mm,uncertainty_mm,limit_mm):
    if metric!='area_mean_uz_on_x_max_mm' or verification!='SUPPORTED_METRIC_ONLY':return 'INDETERMINATE'
    if any(not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) for x in (mean_mm,uncertainty_mm,limit_mm)) or uncertainty_mm<0 or limit_mm<=0:raise ValueError('invalid metric or requirement')
    value=abs(mean_mm);lower=max(0.,value-uncertainty_mm);upper=value+uncertainty_mm
    if upper<=limit_mm:return 'MET_WITHIN_NUMERICAL_MODEL'
    if lower>limit_mm:return 'NOT_MET_WITHIN_NUMERICAL_MODEL'
    return 'INDETERMINATE'

def decide(study,expected_physical_id,expected_manifest_sha256,limit_mm,source):
    if not re.fullmatch('[a-f0-9]{64}',expected_physical_id or '') or not re.fullmatch('[a-f0-9]{64}',expected_manifest_sha256 or ''):raise ValueError('external physical identity and manifest SHA-256 are required')
    if not isinstance(source,str) or not source.strip():raise ValueError('requirement source required')
    if isinstance(limit_mm,bool) or not isinstance(limit_mm,(int,float)) or not math.isfinite(limit_mm) or limit_mm<=0:raise ValueError('invalid limit')
    root=Path(study).resolve(strict=True);evidence=verify(root,expected_manifest_sha256)
    if evidence['physical_id']!=expected_physical_id:raise ValueError('verification scope does not match expected physical case')
    res=json.loads((root/'results.json').read_text());p=json.loads((root/'protocol.json').read_text());rows=res['rows'];v=rows[-1]['production_mean_uz_mm']
    # Conservative model-discrepancy envelope; no statistical confidence is claimed.
    u=max(abs(rows[-1]['production_mean_uz_mm']-rows[-1]['reference_p2_mm']),abs(rows[-1]['reference_p2_mm']-rows[0]['reference_p2_mm']))
    return {'schema':'ives-numerical-decision-v1','study_id':res['study_id'],'physical_id':expected_physical_id,'manifest_sha256':expected_manifest_sha256,'metric':p['metric'],'value_mm':v,'uncertainty_envelope_mm':u,'limit_mm':limit_mm,'requirement_source':source,'numerical_decision':evaluate(res['numerical_verification'],p['metric'],v,u,limit_mm),'numerical_verification':res['numerical_verification'],'physical_validation':'NOT_PERFORMED','engineering_acceptance':'NOT_ASSESSED','limitations':'Numerical decision applies only to the case, load, metric and model in the evidence; unsigned digest must come from an independent trusted channel.'}
