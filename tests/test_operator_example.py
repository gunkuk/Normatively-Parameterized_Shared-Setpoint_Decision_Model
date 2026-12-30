"""Regression checks for the published Fig. 11 choices."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import unittest

import numpy as np

from scripts.operator_example import QUESTIONS, example, practice_questions, render_demo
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

    def test_whole_figure(self):
        expected = [
            [25, 1.20, 5.00], [24.6, 1.28, 4.60], [24, 1.40, 4.00],
            [23.6, 1.64, 3.60], [22.5, 2.30, 2.50],
        ]
        result = example()
        rows = [[p["temperature"], p["average"], p["maximum"]] for p in result["policies"]]
        np.testing.assert_allclose(rows, expected, atol=1e-9, rtol=0)
        a, b = result["questions"][0]["options"]
        np.testing.assert_allclose([a["scores"], b["scores"]],
                                   [[.900, .667, .926], [.867, .833, .969]], atol=.0005)
        self.assertEqual(example("AA")["compatible"], [0, 1, 2])
        self.assertEqual(example("BB")["compatible"], [4])
        self.assertEqual(example("BA")["compatible"], [])

    def test_additional_comparisons(self):
        pool = practice_questions()
        self.assertEqual(len(pool), 128)
        self.assertEqual(len({tuple(q["desired"]) for q in pool}), len(pool))
        for q in pool:
            self.assertNotIn(q["desired"], QUESTIONS)
            a, b = q["options"]
            self.assertLess(a["average"], b["average"])
            self.assertGreater(a["maximum"], b["maximum"])
            self.assertTrue(q["preferred"]["A"])
            self.assertTrue(q["preferred"]["B"])
            self.assertFalse(set(q["preferred"]["A"]) & set(q["preferred"]["B"]))

    def test_offline_page_is_current(self):
        page = Path(__file__).resolve().parents[1] / "results/manuscript/Fig_11.html"
        self.assertEqual(page.read_text(encoding="utf-8"), render_demo())
