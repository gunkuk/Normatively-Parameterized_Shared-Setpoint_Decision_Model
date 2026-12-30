"""Regression checks for the published Fig. 11 choices."""
from contextlib import redirect_stdout
from io import StringIO
import unittest

import numpy as np

from scripts.operator_example import run, CURRENT, GRID, thermal_utility, welfare, metrics


class OperatorExample(unittest.TestCase):
    def test_table_s11(self):
        with redirect_stdout(StringIO()):
            roots, rules = run()
            _, incompatible = run("BA")
        np.testing.assert_allclose(roots, [3.402858816, 1.725910795], atol=1e-8, rtol=0)
        self.assertEqual(rules, {2})
        self.assertFalse(incompatible)
        utilities = thermal_utility(GRID[:, None], CURRENT)
        best = np.argmax(welfare(utilities, 2))
        self.assertAlmostEqual(GRID[best], 23.6)
        np.testing.assert_allclose(metrics(utilities[best]), [.727, .400, .883], atol=.0005)
