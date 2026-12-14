import json
import tempfile
import unittest
from pathlib import Path
from ives.chain import digest, execute, verify

class ChainTests(unittest.TestCase):
    def test_missing_material_and_unsupported_boundary(self):
        source=Path('examples/bracket/dossier.json')
        with tempfile.TemporaryDirectory() as temp:
            d=json.loads(source.read_text()); d['material'].pop('young_mpa')
            path=Path(temp)/'dossier.json'; path.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError,'young_mpa'): execute(path, Path(temp)/'out')
            d['material']['young_mpa']=2000; d['load']['direction']='+X'; path.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError,'unsupported'): execute(path, Path(temp)/'out')
    def test_integrity_tampering_and_invalid_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); (root/'assessment.json').write_text(json.dumps({'case_id':'case','run_id':'run'})); (root/'data').write_text('original')
            manifest={'case_id':'case','run_id':'run','artifacts':{'data':digest(root/'data'),'assessment.json':digest(root/'assessment.json')}}
            (root/'manifest.json').write_text(json.dumps(manifest)); self.assertEqual(verify(root)['integrity'],'verified')
            (root/'data').write_text('tampered')
            with self.assertRaises(ValueError): verify(root)
            manifest['artifacts']['data']='abc'; (root/'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaises(ValueError): verify(root)
            (root/'data').unlink()
            with self.assertRaises(ValueError): verify(root)
