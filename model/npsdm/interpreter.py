"""Recalculate the revised manuscript's group decisions and welfare outcomes."""
import numpy as np

from . import settings
from .desired_setpoint import rounded_mean
from .rules import GRID, TOL, _pmv_fanger, tie_choice
from .social import metrics, welfare
from .utility import thermal_utility as utility

RULES = ("pmv", "coverage", "mean", "median", "A0", "A0.5", "A1", "A2", "Ainf")
METRICS = ("efficiency", "equity", "equality")
EPS = settings.ATKINSON_EPSILONS


def evaluate(people, groups, width=settings.UTILITY_WIDTH_C, band=settings.COVERAGE_BAND_C):
    representatives = people.representative_c.to_numpy()
    pmv = np.array([
        [_pmv_fanger(t, t, settings.PMV_AIR_SPEED_M_S, settings.PMV_RELATIVE_HUMIDITY, met,
                     settings.PMV_CLO) for t in GRID]
        for met in people.met
    ])
    shape = (len(groups), len(RULES))
    temperatures = np.empty(shape)
    values = np.empty((*shape, len(METRICS)))
    spans = np.zeros(shape)
    ties = np.ones(shape, dtype=int)
    lower = np.empty_like(values)
    upper = np.empty_like(values)
    heterogeneity = np.empty(len(groups))
    for row, group in enumerate(groups):
        desired = representatives[group]
        heterogeneity[row] = desired.std(ddof=0)
        u = utility(GRID[:, None], desired, width)
        by_temperature = metrics(u)
        scores = [
            -np.abs(pmv[group].mean(axis=0)),
            (np.abs(GRID[:, None] - desired) <= band + 1e-12).sum(axis=1),
            None, None, *(welfare(u, epsilon) for epsilon in EPS),
        ]
        for rule, score in enumerate(scores):
            if score is None:
                t = rounded_mean(desired, ".1") if rule == 2 else np.median(desired)
                value = metrics(utility(t, desired, width))
                low = high = value
            else:
                candidates = np.flatnonzero(score >= score.max() - TOL)
                chosen = score.argmax() if rule == 0 else tie_choice(desired, candidates)
                t, value = GRID[chosen], by_temperature[chosen]
                ties[row, rule] = len(candidates)
                spans[row, rule] = np.ptp(GRID[candidates])
                low = by_temperature[candidates].min(axis=0)
                high = by_temperature[candidates].max(axis=0)
            temperatures[row, rule], values[row, rule] = t, value
            lower[row, rule], upper[row, rule] = low, high
    return dict(temperatures=temperatures, values=values, H=heterogeneity, tie_count=ties,
                span=spans, low=lower, high=upper)
