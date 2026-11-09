"""The targeted harness can combine independent filters in one run."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import main


class HarnessFiltering(unittest.TestCase):
    def test_harness_filter_union_preserves_order_without_duplicates(self):
        class Sample(unittest.TestCase):
            def test_alpha(self): pass
            def test_beta(self): pass
            def test_gamma(self): pass

        suite = unittest.TestSuite([
            unittest.TestSuite([Sample('test_alpha'), Sample('test_beta')]),
            Sample('test_gamma'),
        ])
        self.assertIs(main.select_harness_tests(suite, None), suite)
        selected = main.select_harness_tests(suite, ['test_alpha', 'alpha', 'test_gamma'])
        self.assertEqual([test._testMethodName for test in selected], ['test_alpha', 'test_gamma'])
        self.assertEqual(main.select_harness_tests(suite, ['absent']).countTestCases(), 0)
        with self.assertRaises(ValueError):
            main.select_harness_tests(suite, [''])
