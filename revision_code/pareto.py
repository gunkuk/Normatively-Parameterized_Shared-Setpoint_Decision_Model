"""Full-grid Pareto membership and optimal sets for the R2 epsilon grid."""
import numpy as np

from npsdm import submission
from npsdm.rules import GRID, TOL
from npsdm.settings import ATKINSON_EPSILONS
from npsdm.social import metrics, welfare
from npsdm.utility import thermal_utility as utility

EPS = np.r_[np.arange(1001) / 10, np.inf]
ANCHORS = [0, 5, 10, 20, 1001]


def dominates(challengers, targets):
    diff = challengers[:, None, :] - targets[None, :, :]
    return (diff >= -TOL).all(axis=-1) & (diff > TOL).any(axis=-1)


def stable_optima(u):
    """Bound the power mean by min(u) * N**(1/(epsilon-1)) for epsilon > 1."""
    minima = u.min(axis=1)
    maximum_minimum = minima.max()
    optimal = np.zeros((len(EPS), len(u)), dtype=bool)
    for i, epsilon in enumerate(EPS[:11]):
        score = welfare(u, epsilon)
        optimal[i] = score >= score.max() - TOL
    for lo, hi in zip((11, 20, 40, 80, 160, 320, 640), (20, 40, 80, 160, 320, 640, 1001)):
        upper = minima * u.shape[1] ** (1 / (EPS[lo] - 1))
        candidates = np.flatnonzero(upper >= maximum_minimum - TOL - 1e-13)
        power = (1 - EPS[lo:hi])[:, None, None]
        log_ratio = np.log(u[candidates] / minima[candidates, None])
        score = minima[candidates] * np.exp(np.log(np.exp(power * log_ratio).mean(axis=-1)) / power[..., 0])
        optimal[lo:hi, candidates] = score >= score.max(axis=1, keepdims=True) - TOL
    optimal[-1] = minima >= maximum_minimum - TOL
    return optimal


def direct_check(u, values, frontier, optimal):
    """Independent scalar-axis Pareto check and unpruned log-sum-exp power means."""
    direct = np.array([not any(
        np.all(other >= target - TOL) and np.any(other > target + TOL) for other in values
    ) for target in values])
    np.testing.assert_array_equal(direct, frontier)
    logu = np.log(u)
    for i, epsilon in enumerate(EPS):
        if epsilon == 1:
            score = np.exp(logu.mean(axis=1))
        elif np.isinf(epsilon):
            score = u.min(axis=1)
        else:
            p = 1 - epsilon
            score = np.exp((np.logaddexp.reduce(p * logu, axis=1) - np.log(u.shape[1])) / p)
        np.testing.assert_array_equal(score >= score.max() - TOL, optimal[i],
                                      err_msg=f"epsilon={epsilon}")


def calculate(d, selected, selected_values, selected_ties):
    u = utility(GRID[:, None], d, 6)
    # Integer tenths give an independent check for every grid utility.
    distances = abs(np.rint(10 * GRID).astype(int)[:, None] - (10 * d).astype(int))
    np.testing.assert_allclose(u, np.maximum(.001, (60 - distances) / 60), atol=1e-14, rtol=0)
    values = metrics(u)
    # Pairwise absolute differences are independent of the sorted-utility Gini formula.
    gini = abs(u[:, :, None] - u[:, None, :]).mean(axis=(1, 2)) / (2 * u.mean(axis=1))
    np.testing.assert_allclose(values, np.stack([u.mean(1), u.min(1), 1-gini], axis=1), atol=1e-14, rtol=0)
    nine = ~dominates(selected_values, selected_values).any(axis=0)
    challengers = dominates(values, selected_values)
    full = ~challengers.any(axis=0)
    frontier = ~dominates(values, values).any(axis=0)
    idx = np.searchsorted(GRID, selected)
    on_grid = GRID[np.minimum(idx, len(GRID)-1)] == selected
    np.testing.assert_allclose(values[idx[on_grid]], selected_values[on_grid], atol=1e-14, rtol=0)
    np.testing.assert_array_equal(frontier[idx[on_grid]], full[on_grid])
    if on_grid.all():
        assert np.all(nine | ~full)
    np.testing.assert_array_equal(nine, submission.non_dominated(selected_values))
    optimal = stable_optima(u)
    for j, (anchor, epsilon) in enumerate(zip(ANCHORS, ATKINSON_EPSILONS)):
        score = welfare(u, epsilon)
        np.testing.assert_array_equal(optimal[anchor], score >= score.max() - TOL)
        assert optimal[anchor, idx[j+4]] and on_grid[j+4]
    np.testing.assert_array_equal(optimal[ANCHORS].sum(1), selected_ties[4:])
    assert frontier.any() and optimal.any(axis=1).all()
    witnesses = np.where(full, -1, challengers.argmax(axis=0))
    return dict(welfare=values, frontier=frontier, nine=nine, full=full, on_grid=on_grid,
                witness=witnesses, optimal=np.packbits(optimal, axis=1))
