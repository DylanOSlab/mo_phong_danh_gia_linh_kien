import hashlib, importlib.util, json, tempfile, unittest
from pathlib import Path
from ives.axial_reference import run as run_axial, decide as decide_axial, verify as verify_axial
from ives.independent_study import run as compare, verify as verify_comparison

@unittest.skipIf(importlib.util.find_spec('skfem') is None,'optional independent solver not installed')
class ReferenceClosureTests(unittest.TestCase):
    def test_axial_gate_scope_margin_and_rehashed_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            root=run_axial('examples/axial_reference_protocol.json',td);m=json.loads((root/'manifest.json').read_text());case=m['physical_id'];sha=hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest()
            for limit,expected in ((.006,'MET_WITHIN_NUMERICAL_MODEL'),(.004,'NOT_MET_WITHIN_NUMERICAL_MODEL'),(.005,'INDETERMINATE')):
                d=decide_axial(root,case,sha,limit,'synthetic test');self.assertEqual(d['decision'],expected);self.assertEqual(d['engineering_acceptance'],'NOT_ASSESSED')
            with self.assertRaisesRegex(ValueError,'case mismatch'):decide_axial(root,'0'*64,sha,.006,'synthetic')
            with self.assertRaisesRegex(ValueError,'digest mismatch'):decide_axial(root,case,'0'*64,.006,'synthetic')
            result=json.loads((root/'results.json').read_text());result['rows'][0]['mean_ux_mm']=.1;(root/'results.json').write_text(json.dumps(result));m['artifacts']['results.json']=hashlib.sha256((root/'results.json').read_bytes()).hexdigest();(root/'manifest.json').write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,'recalculation mismatch'):verify_axial(root)
    def test_matched_bracket_reference_and_scope(self):
        with tempfile.TemporaryDirectory() as td:
            root=compare('examples/bracket_surface/dossier.json','examples/independent_protocol.json',td);result=json.loads((root/'results.json').read_text());self.assertEqual(result['numerical_verification'],'INDETERMINATE');self.assertLess(result['rows'][1]['p1_agreement_mm'],1e-6);self.assertGreater(result['p1_p2_relative_gap'],.05)
            m=json.loads((root/'manifest.json').read_text());original=(root/'skfem_5_p1.json').read_text(); original_results=(root/'results.json').read_text();v=json.loads(original);v['value_mm']+=.01;(root/'skfem_5_p1.json').write_text(json.dumps(v));results=json.loads(original_results);results['rows'][0]['reference_p1_mm']=v['value_mm'];results['rows'][0]['p1_agreement_mm']=abs(results['rows'][0]['production_mean_uz_mm']-v['value_mm']);(root/'results.json').write_text(json.dumps(results));m['artifacts']['skfem_5_p1.json']=hashlib.sha256((root/'skfem_5_p1.json').read_bytes()).hexdigest();m['artifacts']['results.json']=hashlib.sha256((root/'results.json').read_bytes()).hexdigest();(root/'manifest.json').write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,'reference recomputation mismatch'):verify_comparison(root)
            (root/'skfem_5_p1.json').write_text(original);(root/'results.json').write_text(original_results);m['artifacts']['skfem_5_p1.json']=hashlib.sha256((root/'skfem_5_p1.json').read_bytes()).hexdigest();m['artifacts']['results.json']=hashlib.sha256((root/'results.json').read_bytes()).hexdigest()
            protocol=json.loads((root/'protocol.json').read_text());protocol['max_p1_p2_relative_gap']=.9;(root/'protocol.json').write_text(json.dumps(protocol));m['artifacts']['protocol.json']=hashlib.sha256((root/'protocol.json').read_bytes()).hexdigest();(root/'manifest.json').write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,'protocol or study identity mismatch'):verify_comparison(root)
