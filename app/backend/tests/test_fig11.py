"""Regression checks for the worked example and the separate adaptive console."""
import numpy as np

from npsdm_app.bank import Bank
from npsdm_app.inference import infer
from npsdm_app.presentation import fixed_question
from npsdm_app.science import choose_temperature, metrics, utility, welfare


def test_figure_11_policy_rows():
    bank = Bank()
    q = fixed_question(bank)
    assert sorted(bank.lookup[q["group_id"]]["desired"]) == [22, 22, 22, 23, 24]
    grid = bank.temperatures
    u = utility(grid, [20, 24, 25, 25, 25])
    for level, target in zip([0, .5, 1, 2, np.inf], [25, 24.6, 24, 23.6, 22.5], strict=True):
        i, _ = choose_temperature(grid, u, level)
        np.testing.assert_allclose(grid[i], target, atol=1e-10, rtol=0)
        if level == 2:
            numbers = metrics(u[i])
            np.testing.assert_allclose(
                [numbers[k] for k in ("efficiency", "equity", "equality")],
                [.727, .400, .883], atol=.0005, rtol=0
            )


def test_adaptive_questions_update_beyond_the_worked_example():
    bank = Bank()
    q = fixed_question(bank)
    # Keep the real temperature grid with a small candidate pool for CI.
    bank.groups = bank.groups[:8]
    trials = []
    asked = set()
    for turn in range(12):
        group = bank.lookup[q["group_id"]]
        utilities = utility(bank.temperatures[[q["a"], q["b"]]], group["desired"])
        a, b = welfare(utilities, 2.)
        assert q["id"] not in asked
        asked.add(q["id"])
        trials.append(dict(**q, response=int(b > a)))
        result = infer(bank, trials)
        weights = np.asarray(result["common"]["weights"])
        np.testing.assert_allclose(weights.sum(), 1.)
        assert result["common"]["credible_set"]
        assert np.isfinite(result["common"]["median"])
        if turn < 11:
            q = bank.select(weights, asked)
            assert q["eig_bits"] > 1e-14
    assert len(asked) == 12
    assert abs(result["common"]["median"] - 2.) < .5
