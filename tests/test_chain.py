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
        import shutil
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'package'; shutil.copytree('evidence/wo001/e01',root)
            self.assertEqual(verify(root)['integrity'],'verified')
            manifest=json.loads((root/'manifest.json').read_text())
            manifest['artifacts'].pop('cad/mesh3d.msh'); (root/'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaises(ValueError): verify(root)
            shutil.copy('evidence/wo001/e01/manifest.json',root/'manifest.json')
            (root/'fem/summary.json').write_text('tampered')
            with self.assertRaises(ValueError): verify(root)
            with self.assertRaises(ValueError): verify(root, expected_case='0'*64)

    def test_v2_omission_rejected(self):
        import shutil
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'package'; shutil.copytree('evidence/wo001/e01',root)
            manifest=json.loads((root/'manifest.json').read_text()); manifest['schema']='ives-evidence-v2'
            (root/'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError,'version 2'): verify(root)
