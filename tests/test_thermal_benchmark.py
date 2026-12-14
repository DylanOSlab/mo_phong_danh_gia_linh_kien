import json, tempfile, unittest
from pathlib import Path
from ives.thermal import solve
from ives.benchmark3d import run,verify

class ThermalTest(unittest.TestCase):
    def setUp(self): self.c={'model':'steady_1d_constant_k_insulated_sides','conductivity_w_mk':10,'left_temperature_c':100,'right_temperature_c':20,'segments':10,'source':'synthetic'}
    def test_exact_and_sign(self):
        r=solve([100,4,20],self.c);self.assertAlmostEqual(r['heat_flow_w'],0.64,places=10);self.assertEqual(r['numerical_verification'],'ANALYTICAL_1D_COMPARISON_PASS');self.assertAlmostEqual(r['temperature_c'][5],60)
        self.c['left_temperature_c']=20;self.c['right_temperature_c']=100;self.assertAlmostEqual(solve([100,4,20],self.c)['heat_flow_w'],-0.64)
    def test_invalid_parameters(self):
        self.c['conductivity_w_mk']=-1
        with self.assertRaises(ValueError):solve([100,4,20],self.c)
    def test_manufactured_patch(self):
        with tempfile.TemporaryDirectory() as td:
            p=run('examples/benchmark3d_protocol.json',td);self.assertEqual(verify(p)['decision'],'VERIFIED_FOR_AFFINE_PATCH_ONLY')
            (p/'mesh_5/solver/stress.csv').write_text('tampered')
            with self.assertRaises(ValueError):verify(p)

    def test_integrated_thermal_and_rehashed_input(self):
        import hashlib
        from ives.assessment import run as assess,verify as verify_assessment
        with tempfile.TemporaryDirectory() as td:
            root=assess('examples/beam_pdf/dossier.json',td);a=json.loads((root/'assessment.json').read_text());self.assertEqual(a['stages'][-1]['name'],'thermal_1d');r=json.loads((root/'thermal_assessment.json').read_text());self.assertAlmostEqual(r['heat_flow_w'],0.64);self.assertEqual(verify_assessment(root)['integrity'],'verified')
            r['heat_flow_w']=999;(root/'thermal_assessment.json').write_text(json.dumps(r));m=json.loads((root/'manifest.json').read_text());m['artifacts']['thermal_assessment.json']=hashlib.sha256((root/'thermal_assessment.json').read_bytes()).hexdigest();(root/'manifest.json').write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,'thermal calculation mismatch'):verify_assessment(root)
    def test_uniform_surface_load_and_reaction(self):
        import shutil
        from ives.chain import execute,verify
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/'input';src.mkdir()
            for name in ('dossier.json','component.step','technical.txt'):shutil.copy(Path('examples/bracket')/name,src/name)
            p=src/'dossier.json';d=json.loads(p.read_text());d['load']['distribution']='uniform_surface';p.write_text(json.dumps(d));root=execute(p,Path(td)/'output');f=json.loads((root/'fem/summary.json').read_text());b=f['boundary_evidence'];self.assertAlmostEqual(b['loaded_area_mm2'],320,places=6);self.assertAlmostEqual(b['applied_resultant_n'][2],-10,places=8);self.assertEqual(b['load_mode'],'uniform_surface');self.assertEqual(verify(root)['integrity'],'verified')

    def test_invalid_optional_thermal_preserves_structural(self):
        import shutil
        from ives.assessment import run as assess,verify as verify_assessment
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/'input';shutil.copytree('examples/beam_pdf',src)
            p=src/'dossier.json';d=json.loads(p.read_text());d['thermal']['conductivity_w_mk']=-2;d['material'].pop('catalog_id',None);p.write_text(json.dumps(d));root=assess(p,Path(td)/'output');a=json.loads((root/'assessment.json').read_text());self.assertEqual(a['state'],'COMPLETED_WITH_LIMITATIONS');self.assertEqual(a['stages'][0]['state'],'COMPLETED');self.assertEqual(a['stages'][-1]['state'],'BLOCKED');self.assertEqual(verify_assessment(root)['integrity'],'verified')

    def test_material_reference_does_not_fill_or_override(self):
        from ives.materials import reconcile
        d=json.loads(Path('examples/beam_pdf/dossier.json').read_text());self.assertEqual(reconcile(d)['status'],'REFERENCE_MATCH_ONLY_NOT_CERTIFICATION');d['material']['young_mpa']=3000
        with self.assertRaisesRegex(ValueError,'material/catalog conflict'):reconcile(d)
