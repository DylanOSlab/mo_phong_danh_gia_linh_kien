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
