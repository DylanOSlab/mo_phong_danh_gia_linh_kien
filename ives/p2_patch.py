"""Non-affine quadratic manufactured 3D patch for P1/P2 elasticity."""
import hashlib,importlib.metadata,json,math,re,shutil,subprocess,uuid
from pathlib import Path
import numpy as np
from .chain import digest,write
ROOT=Path(__file__).resolve().parents[1]

def supported(p):
    return p.get('schema')=='ives-p2-nonaffine-patch-v1' and p.get('box_mm')==[20,10,10] and p.get('mesh_mm')==[5,3] and p.get('young_mpa')==2000 and p.get('poisson')==.3 and p.get('alpha_per_mm')==.00001 and p.get('displacement')=='ux=0, uy=0, uz=alpha*x^2' and p.get('boundary')=='exact displacement on all exterior faces' and p.get('body_force')=='fz=-2*mu*alpha; fx=fy=0' and p.get('max_p2_rms_error_mm')==1e-8

def solve(mesh_path,order,p):
    import gmsh,skfem
    from skfem import MeshTet,Basis,ElementVector,ElementTetP1,ElementTetP2,asm,LinearForm,condense,solve as solve_linear
    from skfem.models.elasticity import linear_elasticity
    gmsh.initialize()
    try:
        gmsh.option.setNumber('General.Terminal',0);gmsh.open(str(mesh_path));tags,flat,_=gmsh.model.mesh.getNodes();xyz=np.asarray(flat,dtype=float).reshape(-1,3);idx={int(v):i for i,v in enumerate(tags)};types,_,conns=gmsh.model.mesh.getElements(3);parts=[np.array([[idx[int(v)] for v in row] for row in np.asarray(c,dtype=int).reshape(-1,4)]) for t,c in zip(types,conns) if int(t)==4]
    finally:gmsh.finalize()
    if not parts:raise ValueError('missing tetrahedra')
    tet=np.vstack(parts)
    if len(tet)>2000 or not np.allclose(xyz.min(axis=0),[0,0,0],atol=1e-7,rtol=0) or not np.allclose(xyz.max(axis=0),p['box_mm'],atol=1e-7,rtol=0):raise ValueError('invalid benchmark geometry or mesh budget')
    mesh=MeshTet(xyz.T,tet.T);element=ElementVector(ElementTetP1() if order==1 else ElementTetP2());basis=Basis(mesh,element,intorder=4);E=p['young_mpa'];nu=p['poisson'];alpha=p['alpha_per_mm'];mu=E/(2*(1+nu));lam=E*nu/((1+nu)*(1-2*nu))
    @LinearForm
    def body(v,w):return (-2*mu*alpha)*v[2]
    A=asm(linear_elasticity(lam,mu),basis);b=asm(body,basis);D=basis.get_dofs().all();u=np.zeros(basis.N);z=basis.split_indices()[2];u[z]=alpha*basis.doflocs[0,z]**2;K,bb,u,free=condense(A,b,x=u,D=D)
    if not len(free):raise ValueError('no interior benchmark degrees of freedom')
    u[free]=solve_linear(K,bb);residual=float(np.linalg.norm(K@u[free]-bb)/max(np.linalg.norm(bb),1e-30));interp=basis.interpolate(u);x=basis.global_coordinates().value[0];error=interp[2]-alpha*x*x;rms=float(np.sqrt(np.sum(error*error*basis.dx)/np.sum(basis.dx)));maxq=float(np.max(np.abs(error)))
    if not np.isfinite(u).all() or not math.isfinite(rms):raise ValueError('nonfinite solution')
    return {'order':order,'nodes':len(xyz),'tetrahedra':len(tet),'dofs':int(basis.N),'interior_dofs':len(free),'rms_uz_error_mm':rms,'max_quadrature_uz_error_mm':maxq,'relative_linear_residual':residual,'solver':'scikit-fem','solver_version':skfem.__version__}

def run(protocol,output):
    import gmsh
    p=json.loads(Path(protocol).read_text())
    if not supported(p):raise ValueError('unsupported manufactured patch protocol')
    root=Path(output).resolve()/uuid.uuid4().hex;root.mkdir(parents=True);write(root/'protocol.json',p);(root/'source').mkdir();shutil.copy2(Path(__file__),root/'source/p2_patch.py');rows=[]
    try:
        for h in p['mesh_mm']:
            mp=root/f'mesh_{h}.msh';gmsh.initialize()
            try:
                gmsh.option.setNumber('General.Terminal',0);gmsh.model.add('nonaffine_box');gmsh.model.occ.addBox(0,0,0,*p['box_mm']);gmsh.model.occ.synchronize();gmsh.option.setNumber('Mesh.MeshSizeMin',h);gmsh.option.setNumber('Mesh.MeshSizeMax',h);gmsh.model.mesh.generate(3);gmsh.write(str(mp))
            finally:gmsh.finalize()
            for order in (1,2):rows.append({'mesh_mm':h,**solve(mp,order,p)})
        passed=all(r['rms_uz_error_mm']<=p['max_p2_rms_error_mm'] and r['relative_linear_residual']<1e-8 for r in rows if r['order']==2)
        result={'schema':'ives-p2-patch-result-v1','run_id':root.name,'rows':rows,'numerical_decision':'VERIFIED_FOR_NONAFFINE_PATCH_ONLY' if passed else 'INDETERMINATE','source_revision':subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,text=True,capture_output=True).stdout.strip(),'working_tree_dirty':bool(subprocess.run(['git','status','--porcelain'],cwd=ROOT,text=True,capture_output=True).stdout.strip()),'source_sha256':digest(root/'source/p2_patch.py'),'versions':{n:importlib.metadata.version(n) for n in ('gmsh','numpy','scipy','scikit-fem')},'physical_validation':'NOT_PERFORMED','engineering_acceptance':'NOT_ASSESSED','limitation':'Quadratic manufactured Dirichlet/body-force patch; same scikit-fem P2 formulation, not an independent P2 solver or bracket validation.'}
        write(root/'results.json',result);files={str(x.relative_to(root)):digest(x) for x in root.rglob('*') if x.is_file() and x!=root/'manifest.json'};write(root/'manifest.json',{'schema':'ives-p2-patch-evidence-v1','run_id':root.name,'artifacts':files});verify(root);return root
    except Exception as exc:write(root/'failure.json',{'state':'BLOCKED','error':str(exc)});raise

def verify(folder,expected_manifest=None):
    root=Path(folder).resolve(strict=True);m=json.loads((root/'manifest.json').read_text());items=m.get('artifacts',{});required={'protocol.json','results.json','source/p2_patch.py','mesh_5.msh','mesh_3.msh'}
    if m.get('schema')!='ives-p2-patch-evidence-v1' or not isinstance(items,dict) or not required.issubset(items):raise ValueError('missing patch evidence')
    if expected_manifest and digest(root/'manifest.json')!=expected_manifest:raise ValueError('manifest digest mismatch')
    for n,h in items.items():
        f=(root/n).resolve()
        if not f.is_relative_to(root) or not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h) or not f.is_file() or digest(f)!=h:raise ValueError('invalid patch artifact '+n)
    p=json.loads((root/'protocol.json').read_text());r=json.loads((root/'results.json').read_text())
    if not supported(p) or r['run_id']!=m['run_id'] or len(r['rows'])!=4 or r['source_sha256']!=digest(root/'source/p2_patch.py') or r['source_sha256']!=digest(Path(__file__)):raise ValueError('patch scope/source mismatch')
    actual=[]
    for row,(h,o) in zip(r['rows'],[(5,1),(5,2),(3,1),(3,2)]):
        fresh=solve(root/f'mesh_{h}.msh',o,p)
        if row['mesh_mm']!=h or any(row[k]!=fresh[k] for k in ('order','nodes','tetrahedra','dofs','interior_dofs','solver','solver_version')):raise ValueError('patch metadata mismatch')
        if any(not math.isclose(row[k],fresh[k],rel_tol=1e-5,abs_tol=1e-11) for k in ('rms_uz_error_mm','max_quadrature_uz_error_mm','relative_linear_residual')):raise ValueError('patch recalculation mismatch')
        actual.append(fresh)
    passed=all(x['rms_uz_error_mm']<=p['max_p2_rms_error_mm'] and x['relative_linear_residual']<1e-8 for x in actual if x['order']==2)
    if r['numerical_decision']!=('VERIFIED_FOR_NONAFFINE_PATCH_ONLY' if passed else 'INDETERMINATE'):raise ValueError('patch decision mismatch')
    return {'integrity':'verified','run_id':m['run_id'],'decision':r['numerical_decision']}
