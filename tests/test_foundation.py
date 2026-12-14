import unittest
from pathlib import Path
import sys
from ives.core import CaseError, Dossier, Quantity, UnavailableAdapter, plan, run_command, verify_evidence

class FoundationTests(unittest.TestCase):
    def setUp(self):
        self.case = Dossier('bracket', 'a'*64, 'synthetic', Quantity(2000, 'MPa', 'demo'), Quantity(.35, '1', 'demo'), Quantity(10, 'N', 'demo'), 'clamp x_min; load x_max -Z', 'explore displacement')
    def test_plan_and_dependencies(self):
        self.assertEqual(plan(self.case, ['gmsh', 'scipy_fem3d'], {'scipy_fem3d':['gmsh']})['status'], 'planned')
        with self.assertRaises(CaseError): plan(self.case, ['scipy_fem3d'], {'scipy_fem3d':['gmsh']})
    def test_unavailable(self):
        with self.assertRaises(UnavailableAdapter): plan(self.case, ['OpenFOAM'], {})
    def test_missing_and_invalid(self):
        with self.assertRaises(CaseError): Quantity(float('nan'), 'N', 'test').validate('N')
        with self.assertRaises(CaseError): Quantity(10, 'N', '').validate('N')
        with self.assertRaises(CaseError): Quantity(10, 'kg', 'test').validate('N')
    def test_stale_failed_evidence(self):
        with self.assertRaises(CaseError): verify_evidence(self.case, {'case_id':'wrong', 'execution_status':'completed'})
        with self.assertRaises(CaseError): verify_evidence(self.case, {'case_id':self.case.identity(), 'execution_status':'failed'})
        evidence = {'case_id':self.case.identity(), 'execution_status':'completed', 'solver_version':'1', 'result_sha256':'a'*64}
        self.assertEqual(verify_evidence(self.case, evidence)['engineering_acceptance'], 'not assessed')
    def test_failure_propagation(self):
        result = run_command([sys.executable, '-c', 'raise SystemExit(7)'], Path('.'))
        self.assertEqual((result['exit_code'], result['execution_status']), (7, 'failed'))

if __name__ == '__main__': unittest.main()
