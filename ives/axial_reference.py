"""Scoped 3D elastic bar reference: matched analytical solution and scikit-fem."""
import csv,hashlib,importlib.metadata,json,math,os,re,shutil,subprocess,sys,uuid
from pathlib import Path
import numpy as np
from .chain import digest,write
ROOT=Path(__file__).resolve().parents[1]

def fixed_protocol(p):
    return p.get('schema')=='ives-axial-reference-protocol-v1' and p.get('geometry_mm')==[100,10,10] and p.get('mesh_mm')==[8,5] and p.get('orders')==[1,2] and p.get('young_mpa')==2000 and p.get('poisson')==.3 and p.get('force_n')==10 and p.get('max_error_mm')==1e-8 and p.get('max_refinement_change_mm')==1e-8 and p.get('uncertainty_floor_mm')==1e-10 and p.get('metric')=='area_mean_ux_on_x_max_mm' and p.get('boundary')=='x_min ux=0; pin uy,uz at origin; pin uz at (0,10,0); uniform +x traction on x_max'

def solve(meshfile,order,p):
    import gmsh
    import skfem
    from skfem import MeshTet,Basis,FacetBasis,ElementVector,ElementTetP1,ElementTetP2,asm,LinearForm,Functional,condense,solve as linear_solve
    from skfem.models.elasticity import linear_elasticity
    @Functional
    def area(w):return 1+0*w.x[0]
    @Functional
    def ux(w):return w.u[0]
    @LinearForm
    def traction(v,w):return v[0]
    gmsh.initialize()
    try:
        gmsh.option.setNumber('General.Terminal',0);gmsh.open(str(meshfile));tags,coords,_=gmsh.model.mesh.getNodes();xyz=np.asarray(coords).reshape(-1,3);ids={int(t):i for i,t in enumerate(tags)};types,_,conns=gmsh.model.mesh.getElements(3);parts=[np.array([[ids[int(v)] for v in row] for row in np.asarray(c).reshape(-1,4)]) for t,c in zip(types,conns) if int(t)==4]
    finally:gmsh.finalize()
    if not parts:raise ValueError('missing tetrahedra')
    tet=np.vstack(parts)
    if len(tet)>6000 or not np.allclose(xyz.min(axis=0),[0,0,0],atol=1e-7,rtol=0) or not np.allclose(xyz.max(axis=0),p['geometry_mm'],atol=1e-7,rtol=0):raise ValueError('invalid reference geometry or resource limit')
    mesh=MeshTet(xyz.T,tet.T);left=mesh.facets_satisfying(lambda x:np.isclose(x[0],0,rtol=0,atol=1e-7),boundaries_only=True);right=mesh.facets_satisfying(lambda x:np.isclose(x[0],100,rtol=0,atol=1e-7),boundaries_only=True)
    origin=np.flatnonzero(np.linalg.norm(xyz-[0,0,0],axis=1)<1e-7);pin=np.flatnonzero(np.linalg.norm(xyz-[0,10,0],axis=1)<1e-7)
    if len(origin)!=1 or len(pin)!=1 or not len(left) or not len(right):raise ValueError('reference supports unavailable')
    el=ElementVector(ElementTetP1() if order==1 else ElementTetP2());basis=Basis(mesh,el);fb=FacetBasis(mesh,el,facets=right,intorder=4);surface=float(asm(area,fb));E=p['young_mpa'];nu=p['poisson'];lam=E*nu/((1+nu)*(1-2*nu));mu=E/(2*(1+nu));A=asm(linear_elasticity(lam,mu),basis);b=asm(traction,fb)*p['force_n']/surface
    fixed=basis.get_dofs(facets=left).all(['u^1']);D=np.unique(np.r_[fixed,basis.nodal_dofs[1,origin[0]],basis.nodal_dofs[2,origin[0]],basis.nodal_dofs[2,pin[0]]]);u=linear_solve(*condense(A,b,D=D));value=float(asm(ux,fb,u=fb.interpolate(u))/surface)
    return {'mesh_nodes':len(xyz),'tetrahedra':len(tet),'dofs':int(basis.N),'area_mm2':surface,'applied_resultant_n':float(b[basis.split_indices()[0]].sum()),'mean_ux_mm':value,'solver':'scikit-fem','solver_version':skfem.__version__}

def evaluate(value,envelope,limit):
    if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in (value,envelope,limit)) or envelope<0 or limit<=0:raise ValueError('invalid decision input')
    if abs(value)+envelope<=limit:return 'MET_WITHIN_NUMERICAL_MODEL'
    if max(0,abs(value)-envelope)>limit:return 'NOT_MET_WITHIN_NUMERICAL_MODEL'
    return 'INDETERMINATE'

def run(protocol,output):
    import gmsh
    p=json.loads(Path(protocol).read_text())
    if not fixed_protocol(p):raise ValueError('unsupported reference protocol')
    root=Path(output).resolve()/uuid.uuid4().hex;root.mkdir(parents=True);write(root/'protocol.json',p);(root/'source').mkdir();shutil.copy2(Path(__file__),root/'source/axial_reference.py')
    physical={k:p[k] for k in ('geometry_mm','young_mpa','poisson','force_n','boundary','metric')};physical_id=hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':')).encode()).hexdigest();write(root/'physical_case.json',{'physical_id':physical_id,'physical_case':physical});rows=[]
    try:
        for h in p['mesh_mm']:
            mp=root/f'mesh_{h}.msh';gmsh.initialize()
            try:
                gmsh.option.setNumber('General.Terminal',0);gmsh.model.add('reference_bar');gmsh.model.occ.addBox(0,0,0,*p['geometry_mm']);gmsh.model.occ.synchronize();gmsh.option.setNumber('Mesh.MeshSizeMin',h);gmsh.option.setNumber('Mesh.MeshSizeMax',h);gmsh.model.mesh.generate(3);gmsh.write(str(mp))
            finally:gmsh.finalize()
            for order in p['orders']:
                row={'mesh_mm':h,'order':order,**solve(mp,order,p)};rows.append(row)
        exact=p['force_n']*p['geometry_mm'][0]/(p['young_mpa']*p['geometry_mm'][1]*p['geometry_mm'][2]);errors=[abs(x['mean_ux_mm']-exact) for x in rows];change=abs(rows[-1]['mean_ux_mm']-rows[1]['mean_ux_mm']);passed=max(errors)<=p['max_error_mm'] and change<=p['max_refinement_change_mm'] and all(abs(x['area_mm2']-100)<1e-8 and abs(x['applied_resultant_n']-10)<1e-8 for x in rows)
        result={'schema':'ives-axial-reference-v1','run_id':root.name,'physical_id':physical_id,'analytical_mean_ux_mm':exact,'rows':rows,'max_analytical_error_mm':max(errors),'p2_mesh_change_mm':change,'numerical_verification':'VERIFIED_AXIAL_REFERENCE_ONLY' if passed else 'INDETERMINATE','source_revision':subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,text=True,capture_output=True).stdout.strip(),'working_tree_dirty':bool(subprocess.run(['git','status','--porcelain'],cwd=ROOT,text=True,capture_output=True).stdout.strip()),'source_sha256':digest(root/'source/axial_reference.py'),'versions':{x:importlib.metadata.version(x) for x in ('gmsh','numpy','scipy','scikit-fem')},'physical_validation':'NOT_PERFORMED','engineering_acceptance':'NOT_ASSESSED'}
        write(root/'results.json',result);files={str(x.relative_to(root)):digest(x) for x in root.rglob('*') if x.is_file() and x!=root/'manifest.json'};write(root/'manifest.json',{'schema':'ives-axial-reference-evidence-v1','run_id':root.name,'physical_id':physical_id,'artifacts':files});verify(root);return root
    except Exception as exc:write(root/'failure.json',{'status':'blocked','error':str(exc)});raise

def verify(folder,expected_manifest=None):
    root=Path(folder).resolve(strict=True);m=json.loads((root/'manifest.json').read_text());items=m.get('artifacts',{});required={'protocol.json','physical_case.json','results.json','source/axial_reference.py','mesh_8.msh','mesh_5.msh'}
    if m.get('schema')!='ives-axial-reference-evidence-v1' or not required.issubset(items):raise ValueError('missing axial evidence')
    if expected_manifest and digest(root/'manifest.json')!=expected_manifest:raise ValueError('external digest mismatch')
    for n,h in items.items():
        x=(root/n).resolve()
        if not x.is_relative_to(root) or not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h) or not x.is_file() or digest(x)!=h:raise ValueError('invalid axial artifact '+n)
    p=json.loads((root/'protocol.json').read_text());case=json.loads((root/'physical_case.json').read_text());r=json.loads((root/'results.json').read_text());physical={k:p[k] for k in ('geometry_mm','young_mpa','poisson','force_n','boundary','metric')};pid=hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    if not fixed_protocol(p) or case['physical_case']!=physical or case['physical_id']!=pid or r['physical_id']!=pid or m['physical_id']!=pid or r['run_id']!=m['run_id'] or len(r['rows'])!=4 or digest(root/'source/axial_reference.py')!=r['source_sha256'] or digest(Path(__file__))!=r['source_sha256']:raise ValueError('axial scope or source mismatch')
    values=[]
    for row,(h,order) in zip(r['rows'],[(8,1),(8,2),(5,1),(5,2)]):
        fresh=solve(root/f'mesh_{h}.msh',order,p)
        if row['mesh_mm']!=h or row['order']!=order or row['solver_version']!=fresh['solver_version'] or row['solver']!=fresh['solver'] or row['mesh_nodes']!=fresh['mesh_nodes'] or row['tetrahedra']!=fresh['tetrahedra'] or row['dofs']!=fresh['dofs'] or not math.isclose(row['area_mm2'],fresh['area_mm2'],abs_tol=1e-10) or not math.isclose(row['applied_resultant_n'],fresh['applied_resultant_n'],abs_tol=1e-10) or not math.isclose(row['mean_ux_mm'],fresh['mean_ux_mm'],rel_tol=1e-9,abs_tol=1e-11) or not math.isclose(fresh['area_mm2'],100,abs_tol=1e-8) or not math.isclose(fresh['applied_resultant_n'],10,abs_tol=1e-8):raise ValueError('axial recalculation mismatch')
        values.append(fresh['mean_ux_mm'])
    exact=p['force_n']*p['geometry_mm'][0]/(p['young_mpa']*p['geometry_mm'][1]*p['geometry_mm'][2]);error=max(abs(x-exact) for x in values);change=abs(values[-1]-values[1]);passed=error<=p['max_error_mm'] and change<=p['max_refinement_change_mm']
    if not math.isclose(r['analytical_mean_ux_mm'],exact,abs_tol=1e-15) or not math.isclose(r['max_analytical_error_mm'],error,abs_tol=1e-12) or not math.isclose(r['p2_mesh_change_mm'],change,abs_tol=1e-12) or r['numerical_verification']!=('VERIFIED_AXIAL_REFERENCE_ONLY' if passed else 'INDETERMINATE'):raise ValueError('axial decision mismatch')
    return {'integrity':'verified','physical_id':pid,'run_id':m['run_id'],'decision':r['numerical_verification']}

def decide(folder,expected_case,expected_manifest,limit,source):
    if not re.fullmatch('[a-f0-9]{64}',expected_case or '') or not re.fullmatch('[a-f0-9]{64}',expected_manifest or '') or not isinstance(source,str) or not source.strip():raise ValueError('external case, manifest digest and source required')
    root=Path(folder).resolve();v=verify(root,expected_manifest)
    if v['physical_id']!=expected_case:raise ValueError('axial case mismatch')
    p=json.loads((root/'protocol.json').read_text());r=json.loads((root/'results.json').read_text());value=r['rows'][-1]['mean_ux_mm'];envelope=max(r['max_analytical_error_mm'],r['p2_mesh_change_mm'])+p['uncertainty_floor_mm']
    decision=evaluate(value,envelope,limit) if v['decision']=='VERIFIED_AXIAL_REFERENCE_ONLY' else 'INDETERMINATE'
    return {'schema':'ives-axial-numerical-decision-v1','physical_id':expected_case,'manifest_sha256':expected_manifest,'metric':p['metric'],'value_mm':value,'numerical_envelope_mm':envelope,'limit_mm':limit,'source':source,'decision':decision,'scope':'specified synthetic axial bar and boundary conditions only','physical_validation':'NOT_PERFORMED','engineering_acceptance':'NOT_ASSESSED'}
