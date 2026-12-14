"""Steady one-dimensional conductive heat transfer in a rectangular bar."""
import math
import numpy as np
from scipy.linalg import solve_banded

def solve(extent_mm, config):
    if not isinstance(config,dict) or config.get('model')!='steady_1d_constant_k_insulated_sides':raise ValueError('unsupported thermal model')
    if not isinstance(config.get('source'),str) or not config['source'].strip():raise ValueError('thermal parameter source required')
    k=config.get('conductivity_w_mk');left=config.get('left_temperature_c');right=config.get('right_temperature_c');segments=config.get('segments')
    for name,value,lo,hi in [('conductivity',k,1e-6,10000),('left temperature',left,-273.15,3000),('right temperature',right,-273.15,3000)]:
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not lo<=value<=hi:raise ValueError('invalid '+name)
    if not isinstance(segments,int) or isinstance(segments,bool) or not 2<=segments<=1000:raise ValueError('thermal segments must be integer 2..1000')
    if len(extent_mm)!=3 or any(not math.isfinite(x) or x<=0 for x in extent_mm):raise ValueError('invalid bar dimensions')
    length=extent_mm[0]/1000;area=(extent_mm[1]*extent_mm[2])/1e6
    n=segments-1;ab=np.zeros((3,n));ab[1,:]=2
    if n>1:ab[0,1:]=-1;ab[2,:-1]=-1
    rhs=np.zeros(n);rhs[0]+=left;rhs[-1]+=right
    interior=solve_banded((1,1),ab,rhs);temperature=np.r_[left,interior,right];x=np.linspace(0,length,segments+1)
    analytic=left+(right-left)*x/length;max_error=float(np.max(np.abs(temperature-analytic)))
    face_flux=-k*area*np.diff(temperature)/(length/segments);mean_flux=float(np.mean(face_flux));reference=k*area*(left-right)/length
    return {'schema':'ives-steady-thermal-v1','model':config['model'],'length_m':length,'area_m2':area,'conductivity_w_mk':k,'boundary_temperature_c':[left,right],'segments':segments,'source':config['source'],'x_m':x.tolist(),'temperature_c':temperature.tolist(),'heat_flow_w':mean_flux,'analytic_heat_flow_w':reference,'max_temperature_error_c':max_error,'max_flux_balance_error_w':float(np.max(np.abs(face_flux-mean_flux))),'numerical_verification':'ANALYTICAL_1D_COMPARISON_PASS' if max_error<=1e-8 and abs(mean_flux-reference)<=1e-8 and float(np.max(np.abs(face_flux-mean_flux)))<=1e-8 else 'INDETERMINATE','physical_validation':'NOT_PERFORMED','engineering_acceptance':'NOT_ASSESSED','limitations':'steady constant conductivity, 1D, insulated sides, no heat generation, no contact or transient effects'}
