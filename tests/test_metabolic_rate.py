"""Check the sex offsets on identical synthetic demographics."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from npsdm.metabolic_rate import normalized_met


class MetabolicRateTests(unittest.TestCase):
    def test_sex_offsets(self):
        base = 700 + 6.25 * (100 * np.sqrt(70 / 28)) - 150
        expected = 1.1 * np.array([base - 161, base + 5]) / (base - 78)
        np.testing.assert_allclose(normalized_met([0, 1], [70, 70], [28, 28], [30, 30]),
                                   expected, rtol=0, atol=1e-14)
        with self.assertRaisesRegex(ValueError, "sex code"):
            normalized_met([2], [70], [28], [30])
