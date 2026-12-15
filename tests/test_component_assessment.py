import json
import tempfile
import unittest
from pathlib import Path
from ives.assessment import run, verify

class ComponentAssessmentTest(unittest.TestCase):
    def test_real_multimethod_and_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            path=run('examples/beam_a/dossier.json',td)
            a=json.loads((path/'assessment.json').read_text())
            self.assertEqual(a['scientific_decision'],'INDETERMINATE')
            self.assertEqual([s['name'] for s in a['stages']],['structural_3d','beam_2d_uncertainty'])
            self.assertEqual(verify(path)['integrity'],'verified')
            (path/'derived_beam_dossier.json').write_text('{}')
            with self.assertRaises(ValueError): verify(path)
    def test_blocked_input_is_recorded(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bad.json';p.write_text('{"analyses":["unknown"]}')
            with self.assertRaises(ValueError): run(p,Path(td)/'out')
            failures=list((Path(td)/'out').glob('*/failure.json'))
            self.assertEqual(len(failures),1)
            self.assertEqual(json.loads(failures[0].read_text())['state'],'BLOCKED')

    def test_document_conflict_and_unit_are_blocked(self):
        import shutil
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)/'source';base.mkdir()
            for name in ('dossier.json','component.step','technical.txt'):
                shutil.copy(Path('examples/beam_a')/name,base/name)
            for statement in ('Load: 20 N','Load: 10 kN','Load: 10 N\nLoad: 10 N'):
                note=base/'technical.txt';note.write_text('Units: mm. Overall dimensions: 100 x 4 x 20.\n'+statement+'\n')
                with self.assertRaises(ValueError): run(base/'dossier.json',Path(td)/'out')
            self.assertEqual(len(list((Path(td)/'out').glob('*/failure.json'))),3)

    def test_metrology_intervals(self):
        from ives.metrology import assess_measurements
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'measurements.csv';p.write_text('axis,measured_mm,uncertainty_mm,source\nx,100.02,0.01,synthetic\ny,4.10,0.03,synthetic\nz,20.30,0.01,synthetic\n')
            values=assess_measurements(p,[100,4,20],.1)
            self.assertEqual([v['comparison'] for v in values],['WITHIN_DECLARED_TOLERANCE','INDETERMINATE','OUTSIDE_DECLARED_TOLERANCE'])

    def test_rehashed_parent_geometry_is_rejected(self):
        import hashlib,shutil
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'case';shutil.copytree('evidence/wo001/mvp_324330b/pdf_case',root)
            a=json.loads((root/'assessment.json').read_text());a['geometry']['extent_mm'][0]+=1
            (root/'assessment.json').write_text(json.dumps(a));(root/'state.json').write_text(json.dumps(a))
            m=json.loads((root/'manifest.json').read_text());m['artifacts']['assessment.json']=hashlib.sha256((root/'assessment.json').read_bytes()).hexdigest();m['artifacts']['state.json']=hashlib.sha256((root/'state.json').read_bytes()).hexdigest();(root/'manifest.json').write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,'geometry or decision mismatch'):verify(root)

    def test_rehashed_study_metric_is_rejected(self):
        import hashlib,shutil
        from ives.study import verify as verify_study
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'study';shutil.copytree('evidence/wo001/mvp_324330b/study',root)
            a=json.loads((root/'results.json').read_text());a['cases'][0]['displacement_mm']+=1
            (root/'results.json').write_text(json.dumps(a))
            m=json.loads((root/'manifest.json').read_text());m['artifacts']['results.json']=hashlib.sha256((root/'results.json').read_bytes()).hexdigest();(root/'manifest.json').write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,'does not match child'):verify_study(root)

    def test_numerical_field_mapping(self):
        import importlib.util
        if importlib.util.find_spec('vtk') is None:self.skipTest('VTK reader unavailable')
        import vtk
        with tempfile.TemporaryDirectory() as td:
            root=run('examples/beam_a/dossier.json',td)
            a=json.loads((root/'assessment.json').read_text())
            self.assertEqual(a['visualization']['state'],'CONNECTED')
            r=vtk.vtkUnstructuredGridReader();r.SetFileName(str(root/'structural_fields.vtk'));r.Update();g=r.GetOutput()
            child=root/'structural'/a['stages'][0]['run_id'];summary=json.loads((child/'fem/summary.json').read_text())
            self.assertEqual(g.GetNumberOfPoints(),summary['nodes']);self.assertEqual(g.GetNumberOfCells(),summary['tetrahedra'])
            self.assertAlmostEqual(g.GetCellData().GetScalars().GetRange()[1],summary['max_von_mises_mpa'])

    def test_nonbeam_blocks_only_inapplicable_model(self):
        import shutil
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)/'input';base.mkdir()
            for n in ('dossier.json','component.step','technical.txt'):shutil.copy(Path('examples/bracket')/n,base/n)
            d=json.loads((base/'dossier.json').read_text());template=json.loads(Path('examples/beam_a/dossier.json').read_text());d['analyses']=template['analyses'];d['beam_model']=template['beam_model'];(base/'dossier.json').write_text(json.dumps(d))
            output=run(base/'dossier.json',Path(td)/'out');a=json.loads((output/'assessment.json').read_text())
            self.assertEqual(a['state'],'COMPLETED_WITH_LIMITATIONS');self.assertEqual(a['stages'][0]['state'],'COMPLETED');self.assertEqual(a['stages'][1]['state'],'BLOCKED');self.assertEqual(verify(output)['integrity'],'verified')

    def test_rehashed_report_metric_is_rejected(self):
        import hashlib,shutil
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'case';shutil.copytree('evidence/wo001/mvp_324330b/pdf_case',root)
            p=root/'report_vi.md';text=p.read_text();self.assertIn('FEM 3D: chuyển vị cực đại 0.580832 mm',text);p.write_text(text.replace('FEM 3D: chuyển vị cực đại 0.580832 mm','FEM 3D: chuyển vị cực đại 0.000001 mm'))
            m=json.loads((root/'manifest.json').read_text());m['artifacts']['report_vi.md']=hashlib.sha256(p.read_bytes()).hexdigest();(root/'manifest.json').write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,'report structural metric mismatch'):verify(root)
