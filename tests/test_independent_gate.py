import unittest
from ives.gate import evaluate
class GateTest(unittest.TestCase):
    def test_outcomes_and_scope(self):
        m='area_mean_uz_on_x_max_mm'
        self.assertEqual(evaluate('SUPPORTED_METRIC_ONLY',m,-.2,.01,.25),'MET_WITHIN_NUMERICAL_MODEL')
        self.assertEqual(evaluate('SUPPORTED_METRIC_ONLY',m,-.3,.01,.25),'NOT_MET_WITHIN_NUMERICAL_MODEL')
        self.assertEqual(evaluate('SUPPORTED_METRIC_ONLY',m,-.25,.01,.25),'INDETERMINATE')
        self.assertEqual(evaluate('INDETERMINATE',m,-.2,.01,.25),'INDETERMINATE')
        self.assertEqual(evaluate('SUPPORTED_METRIC_ONLY','max_displacement_mm',-.2,.01,.25),'INDETERMINATE')
    def test_invalid_limit_and_nonfinite(self):
        with self.assertRaises(ValueError):evaluate('SUPPORTED_METRIC_ONLY','area_mean_uz_on_x_max_mm',float('nan'),.01,.25)
        with self.assertRaises(ValueError):evaluate('SUPPORTED_METRIC_ONLY','area_mean_uz_on_x_max_mm',.2,.01,0)
