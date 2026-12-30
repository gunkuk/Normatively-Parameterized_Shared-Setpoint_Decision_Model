"""Cohort response-processing and tie-policy sensitivity calculations."""
from itertools import product

import numpy as np
import pandas as pd

from npsdm.desired_setpoint import rounded_mean
from npsdm.interpreter import METRICS, RULES, evaluate
from npsdm.rules import GRID, TOL, tie_choice
from npsdm.sampling import draw_groups
from npsdm.social import metrics
from npsdm.utility import thermal_utility


def historical_screen(responses):
    """Apply the original screening to one row per participant and exposure."""
    if len(responses) != 2560 or len(responses.groupby("slot")) != 128:
        raise ValueError("Expected 128 participants with 20 observations each")
    if not responses.groupby("slot").size().eq(20).all() or responses.measured_c.isna().any():
        raise ValueError("Historical screening requires all 20 measured temperatures")
    invalid = responses.reported_c.isna() & responses.preference.notna() & responses.preference.ne(0)
    excluded_a = set(responses.loc[invalid, "slot"])
    remaining = responses[~responses.slot.isin(excluded_a)]
    large_gap = (remaining.measured_c - remaining.perceived_c).abs() > 5
    gap_counts = remaining.loc[large_gap].groupby("slot").size()
    excluded_b = set(gap_counts[gap_counts >= 2].index)
    kept = set(remaining.slot) - excluded_b
    if (len(excluded_a), len(excluded_b), len(kept)) != (39, 27, 62):
        raise ValueError("Historical exclusions differ from 39 and 27")
    return sorted(kept)


def representative(values, method):
    if method == "mean_rounded":
        return rounded_mean(values, "1")
    unique, counts = np.unique(values, return_counts=True)
    modes = unique[counts == counts.max()]
    return min(modes, key=lambda x: (abs(x - np.mean(values)), x))


def cohort_tables(people, observations, historical_slots):
    """Use the screened 62-slot roster and the original-cohort normalized rates."""
    observations = observations.set_index("slot")
    details, tradeoffs = [], []
    for sample in (people, people[people.subject.isin(historical_slots)].reset_index(drop=True)):
        groups, _, _ = draw_groups(len(sample))
        for missing, method in product(("fill_PT", "direct_only"), ("mean_rounded", "mode")):
            column = "filled_c" if missing == "fill_PT" else "reported_c"
            responses = observations.loc[sample.subject, column]
            desired = [representative([float(v) for v in row.split(";") if v != "NA"], method)
                       for row in responses]
            result = evaluate(sample.assign(representative_c=desired), groups)
            values = result["values"]
            means = values.mean(axis=0)
            std = values.std(axis=0, ddof=1)
            prefix = (len(sample), missing, method)
            for index, rule in enumerate(RULES):
                for k, metric in enumerate(METRICS):
                    details.append((*prefix, rule, metric, means[index, k], std[index, k]))
            for start, end in ((4, 5), (5, 6), (6, 7), (7, 8), (4, 8)):
                tradeoffs.append((*prefix, RULES[start], RULES[end], *(means[end] - means[start])))
    return (
        pd.DataFrame(details, columns=["participants", "missing", "representative", "rule", "metric", "mean", "sample_sd"]),
        pd.DataFrame(tradeoffs, columns=["participants", "missing", "representative", "start_rule", "end_rule",
                                         *("delta_" + key for key in METRICS)]),
    )


def alternative_ties(people, groups, baseline, *, equality=False):
    values = baseline["values"].copy()
    counts = {1: [0, 0, 0], 4: [0, 0, 0]}
    desired = people.representative_c.to_numpy()
    for row, group in enumerate(groups):
        d = desired[group]
        distance = np.abs(GRID[:, None] - d)
        utility = thermal_utility(GRID[:, None], d, 6)
        objectives = ((distance <= 2 + 1e-12).sum(axis=1), utility.mean(axis=1))
        for rule, objective in zip(counts, objectives):
            first = np.flatnonzero(objective >= objective.max() - TOL)
            minimum = utility[first].min(axis=1)
            finalists = first[minimum >= minimum.max() - TOL]
            counts[rule][0] += len(first) > 1
            counts[rule][1] += len(finalists) > 1
            if equality:
                scores = metrics(utility[finalists])[:, 2]
                finalists = finalists[scores >= scores.max() - TOL]
                counts[rule][2] += len(finalists) > 1
            values[row, rule] = metrics(utility[tie_choice(d, finalists)])
    return values, {i: c if equality else c[:2] for i, c in counts.items()}


def exchange(values):
    delta = np.diff(values.mean(axis=0)[4:], axis=0)
    loss = -delta[:, 0]
    return np.column_stack((loss, delta[:, 1], delta[:, 2],
                            delta[:, 1] / loss, delta[:, 2] / loss, delta[:, 2] / delta[:, 1]))
