import importlib.util,json,math,tempfile,unittest
from pathlib import Path
from ives.adaptive import plan,validate_protocol
from ives.p2_validate import inspect

class AdaptivePlanTest(unittest.TestCase):
    def test_protocol_and_scope(self):
        p=json.loads(Path('examples/adaptive_protocol.json').read_text());validate_protocol(p)
        changed=dict(p);changed['trigger_p1_p2_relative_gap']=.8
        with self.assertRaises(ValueError):validate_protocol(changed)
        source=Path('examples/bracket_surface/dossier.json').resolve();d=json.loads(source.read_text());pl,_,_=plan(source,d,p);self.assertEqual(pl['case']['goal'],'area_mean_uz_on_x_max_mm');self.assertEqual(pl['initial_mesh_mm'],[5,3]);self.assertEqual(pl['methods'][1]['dependencies'],('ives_p1_surface',))
        d['load']['distribution']='equal_nodal'
        with self.assertRaises(ValueError):plan(source,d,p)

@unittest.skipIf(importlib.util.find_spec('skfem') is None,'optional reference adapter unavailable')
class P2FieldTest(unittest.TestCase):
    def test_true_quadratic_vtk_and_independent_metric(self):
        from ives.p2_adapter import run
        from ives.independent_solver import solve
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'p2';mesh=Path('cad_results/latest/mesh3d.msh');r=run(mesh,out,2000,.35,10);v=inspect(out/'fields_p2.vtk');ref=solve(mesh,2,2000,.35,10)
            self.assertEqual(r['vtk_points']*3,r['dofs']);self.assertEqual(r['vtk_cells'],r['tetrahedra']);self.assertTrue(math.isclose(v['mean_uz_mm'],r['mean_uz_mm'],abs_tol=1e-9));self.assertTrue(math.isclose(r['mean_uz_mm'],ref['value_mm'],abs_tol=1e-8));self.assertLess(max(abs(x) for x in r['reaction_balance_n']),1e-6)
            path=out/'fields_p2.vtk';text=path.read_text();path.write_text(text.replace('CELL_TYPES '+str(r['vtk_cells'])+'\n24\n','CELL_TYPES '+str(r['vtk_cells'])+'\n10\n',1))
            with self.assertRaises(ValueError):inspect(path)
