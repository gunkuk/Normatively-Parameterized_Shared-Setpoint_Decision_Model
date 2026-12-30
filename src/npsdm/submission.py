"""Generate numerical tables and figure inputs for the manuscript."""
from hashlib import sha256
import json
from shutil import copyfile

import numpy as np
import pandas as pd

from .adapter import ROOT, SOURCE, checksum, load_inputs as read_inputs
from .interpreter import METRICS, RULES, evaluate
from .rules import GRID, TOL, _pmv_fanger as _pmv_fanger, tie_choice
from .social import metrics, welfare
from .utility import thermal_utility as utility
from . import settings
from .sampling import draw_groups, group_seed, heterogeneity_quintiles

FIGURES = ROOT / "results"
MAIN_FIGURES = tuple(f"Fig.{i}.png" for i in range(1, 12))
SUPPLEMENTARY_FIGURES = tuple(f"Fig_S{i:02}.png" for i in range(1, 7))


def load_inputs():
    """Provide the app with the same regenerated groups as the paper."""
    people, reference = read_inputs()
    groups, sizes, repetitions = draw_groups(len(people))
    verify_membership(groups, reference)
    subjects = people.subject.to_numpy()
    sampled = pd.DataFrame(dict(
        group_size=sizes, repetition=repetitions,
        members=[";".join(map(str, subjects[group])) for group in groups],
    ))
    return people, sampled, reference


def verify_membership(groups, reference):
    sampled = np.concatenate(groups).astype("<i4").tobytes()
    if sha256(sampled).hexdigest() != reference["membership_sha256"]:
        raise ValueError("Synthetic-group membership did not reproduce")


def figure_paths(reference):
    names = MAIN_FIGURES + SUPPLEMENTARY_FIGURES
    hashes = reference["figure_sha256"]
    if set(hashes) != set(names):
        raise ValueError("The figure manifest is incomplete")
    paths = [FIGURES / "manuscript" / name for name in MAIN_FIGURES]
    paths.extend(FIGURES / "supplementary" / name for name in SUPPLEMENTARY_FIGURES)
    for path in paths:
        if checksum(path) != hashes[path.name]:
            raise ValueError(f"Figure checksum changed: {path.name}")
    return paths


def verify_inputs():
    people, groups, reference = load_inputs()
    figure_paths(reference)
    return dict(status="PASS", participants=len(people), groups=len(groups),
                figures=len(MAIN_FIGURES), supplementary_figures=len(SUPPLEMENTARY_FIGURES))


def non_dominated(values):
    difference = values[..., :, None, :] - values[..., None, :, :]
    dominates = (difference >= -TOL).all(axis=-1) & (difference > TOL).any(axis=-1)
    return ~dominates.any(axis=-2)


def epsilon_decisions(utilities, desired, epsilon):
    """Use the min-utility bound to discard candidates that cannot reach the optimum."""
    minimum = utilities.min(axis=-1)
    winner = minimum.argmax()
    selected = np.full(len(epsilon), winner, dtype=int)
    for k, value in enumerate(epsilon[:11]):
        scores = welfare(utilities, value)
        selected[k] = tie_choice(desired, np.flatnonzero(scores >= scores.max() - TOL))
    for start, stop in zip((11, 20, 40, 80, 160, 320, 640), (20, 40, 80, 160, 320, 640, len(epsilon) - 1)):
        candidates = np.flatnonzero(
            minimum * len(desired) ** (1 / (epsilon[start] - 1)) >= minimum[winner] - TOL
        )
        if len(candidates) == 1:
            continue
        power = 1 - epsilon[start:stop, None, None]
        log_ratio = np.log(utilities[candidates] / minimum[candidates, None])
        scores = minimum[candidates] * np.exp(
            np.log(np.exp(power * log_ratio).mean(axis=-1)) / power[..., 0]
        )
        selected[start:stop] = candidates[scores.argmax(axis=1)]
        for offset in np.flatnonzero((scores >= scores.max(axis=1, keepdims=True) - TOL).sum(axis=1) > 1):
            row = scores[offset]
            selected[start + offset] = tie_choice(desired, candidates[row >= row.max() - TOL])
    return selected


def epsilon_tables(people, groups, result):
    epsilon = np.r_[np.arange(1001) / 10, np.inf]
    anchors = np.array([0, 5, 10, 20, len(epsilon) - 1])
    desired = people.representative_c.to_numpy()
    means = np.zeros((len(epsilon), 3))
    hits = np.empty((4, len(groups), len(epsilon)), dtype=bool)
    for row, group in enumerate(groups):
        d = desired[group]
        u = utility(GRID[:, None], d)
        indices = epsilon_decisions(u, d, epsilon)
        outcomes = metrics(u)[indices]
        if not np.array_equal(GRID[indices[anchors]], result["temperatures"][row, 4:]):
            raise ValueError(f"Dense epsilon anchors differ from main analysis at group {row}")
        means += outcomes
        distance = np.linalg.norm(outcomes[None, :, :2] - result["values"][row, :4, None, :2], axis=-1)
        hits[:, row] = distance <= distance.min(axis=1, keepdims=True) + 1e-12
    means /= len(groups)
    shares = np.zeros((len(epsilon), len(RULES)))
    for rule, hit in enumerate(hits):
        counts = hit.sum(axis=0)
        chosen = np.where(hit, counts, -1).argmax(axis=1)
        shares[:, rule] = np.bincount(chosen, minlength=len(epsilon)) / len(groups)
    shares[anchors, np.arange(4, 9)] = 1
    assignment = pd.DataFrame(shares, columns=RULES).assign(epsilon=epsilon)
    changes = np.diff(means[anchors], axis=0)
    ratios = np.column_stack([
        changes[:, 1] / np.abs(changes[:, 0]),
        changes[:, 2] / np.abs(changes[:, 0]),
        changes[:, 2] / np.abs(changes[:, 1]),
    ])
    exchange = pd.DataFrame(ratios, columns=[
        "equity_per_efficiency_loss", "equality_per_efficiency_loss", "equality_per_equity_gain",
    ])
    exchange.insert(0, "epsilon_end", epsilon[anchors[1:]])
    exchange.insert(0, "epsilon_start", epsilon[anchors[:-1]])
    frontier = pd.DataFrame(means, columns=METRICS).assign(epsilon=epsilon)
    return assignment, frontier, exchange


def cohort_tables(people, demographic_summary):
    desired = people.representative_c
    difference = (desired - people.tp_zero_mean).dropna().to_numpy()
    rng = np.random.default_rng(np.random.SeedSequence([20261030, 1]))
    draws = rng.integers(len(difference), size=(2000, len(difference)))
    low, high = np.quantile(difference[draws].mean(axis=1), [.025, .975])
    neutral_count = np.count_nonzero(np.abs(difference) <= 1 + 1e-12)
    return dict(
        participants=len(people), total_participants=128, observations=20 * len(people),
        representative_mean_c=desired.mean(), representative_median_c=desired.median(),
        representative_sample_sd_c=desired.std(), representative_min_c=desired.min(),
        representative_max_c=desired.max(), within_participant_mean_sd_c=people.within_sd.mean(),
        within_participant_mean_iqr_c=people.within_iqr.mean(), tp_zero_participants=len(difference),
        tp_zero_mean_absolute_difference_c=np.abs(difference).mean(),
        tp_zero_within_1c=int(neutral_count), tp_zero_mean_signed_difference_c=difference.mean(),
        tp_zero_bootstrap_95pct_c=[float(low), float(high)],
        demographic_summary=demographic_summary,
    )


def rule_table(result):
    values = result["values"]
    rows = []
    for index, rule in enumerate(RULES):
        for metric, data in zip(METRICS, values[:, index].T):
            p05, q25, median, q75, p95 = np.quantile(data, [.05, .25, .5, .75, .95])
            # Box-plot whiskers stop at observations within the percentile limits.
            left = min(q25, data[data >= p05].min())
            right = max(q75, data[data <= p95].max())
            rows.append((rule, metric, data.mean(), data.min(), q25, median, q75, data.max(), q75 - q25, left, right))
    return pd.DataFrame(rows, columns=[
        "rule", "metric", "mean", "min", "q25", "median", "q75", "max", "iqr",
        "lower_whisker", "upper_whisker",
    ])


def stratified_tables(sizes, quintiles, result, pareto):
    tables = {}
    values = result["values"]
    for name, strata in (("group_size", sizes), ("heterogeneity_quintile", quintiles)):
        rows = []
        for level in np.unique(strata):
            selected = values[strata == level]
            groups = len(selected)
            means = selected.mean(axis=0)
            eight_rule_gap = np.ptp(selected[:, 1:], axis=1).mean(axis=0)
            rows.extend((level, groups, rule, metric, means[r, m], eight_rule_gap[m])
                        for r, rule in enumerate(RULES) for m, metric in enumerate(METRICS))
        tables[name] = pd.DataFrame(rows, columns=[name, "groups", "rule", "metric", "mean", "mean_8_rule_gap"])
    cells = []
    for size in np.unique(sizes):
        for quintile in np.unique(quintiles[sizes == size]):
            mask = (sizes == size) & (quintiles == quintile)
            cells.append([size, quintile, int(mask.sum()), result["H"][mask].mean(), *pareto[mask].mean(axis=0)])
    tables["group_characteristics_and_nondominance"] = pd.DataFrame(
        cells, columns=["group_size", "heterogeneity_quintile", "groups", "mean_heterogeneity_c", *RULES],
    )
    return tables


def tie_table(result, groups):
    tied = result["tie_count"][groups] > 1
    ranges = 100 * (result["high"][groups] - result["low"][groups]).mean(axis=0)
    rows = []
    for index, rule in enumerate(RULES):
        mask = tied[:, index]
        span = result["span"][groups, index][mask].mean() if mask.any() else np.nan
        rows.append((rule, int(mask.sum()), 100 * mask.mean(), span, *ranges[index]))
    return pd.DataFrame(rows, columns=[
        "rule", "tied_groups", "tied_percent", "mean_tied_temperature_span_c",
        *(metric + "_range_pp" for metric in METRICS),
    ])


def supplementary_tables(people, members, sizes, primary, reference):
    means = primary["values"].mean(axis=0)
    bands = []
    for band in (1, 2, 3):
        result = primary if band == settings.COVERAGE_BAND_C else evaluate(people, members, band=band)
        average = result["values"][:, 1].mean(axis=0)
        ties = np.count_nonzero(result["tie_count"][:, 1] > 1)
        expected_means, expected_ties = reference["supplementary"]["band"][str(band)]
        np.testing.assert_allclose(average, expected_means, rtol=0, atol=1e-12)
        if ties != expected_ties:
            raise ValueError(f"Coverage ties differ at half-width {band}")
        bands.append([band, *average, ties])

    ranks = []
    for width in (4, 6, 8):
        average = means if width == settings.UTILITY_WIDTH_C else evaluate(people, members, width=width)["values"].mean(axis=0)
        delta = average[:, None, :] - average[None, :, :]
        rank = 1 + (delta < -TOL).sum(axis=1) + .5 * ((np.abs(delta) <= TOL).sum(axis=1) - 1)
        np.testing.assert_array_equal(rank, reference["supplementary"]["width_ranks"][str(width)])
        ranks.extend((width, rule, *rank[k]) for k, rule in enumerate(RULES))

    replicas = []
    for seed in range(1, 21):
        alternate, _, _ = draw_groups(len(people), seed=seed)
        replicas.append(evaluate(people, alternate)["values"].mean(axis=0))
    replicas = np.asarray(replicas)
    with np.load(SOURCE / "reference.npz") as expected:
        np.testing.assert_allclose(replicas, expected["seed_means"], rtol=0, atol=1e-12)
    seed_delta = replicas - means

    by_parity = pd.concat([
        tie_table(primary, sizes % 2 == remainder).assign(parity=label, groups=int((sizes % 2 == remainder).sum()))
        for remainder, label in ((1, "odd"), (0, "even"))
    ], ignore_index=True)
    reported = by_parity[by_parity.rule.isin(["coverage", "A0"])].drop(columns=["rule", "parity", "groups"])
    np.testing.assert_array_equal(reported.round(2), reference["supplementary"]["ties_by_parity_rounded"])
    return {
        "Table_S02_coverage_sensitivity": pd.DataFrame(bands, columns=["half_width_c", *METRICS, "tied_groups"]),
        "Table_S03_sampling_seeds": pd.DataFrame(
            [(n, settings.REPETITIONS, group_seed(n)) for n in settings.GROUP_SIZES],
            columns=["group_size", "groups", "seed"],
        ),
        "Table_S08_width_rankings": pd.DataFrame(ranks, columns=["width_c", "rule", *METRICS]),
        "Table_S04_seed_variability": pd.DataFrame([
            (rule, metric, replicas[:, r, m].mean(), replicas[:, r, m].std(ddof=1))
            for r, rule in enumerate(RULES) for m, metric in enumerate(METRICS)
        ], columns=["rule", "metric", "mean", "sample_sd"]),
        "Table_S06_tie_ranges": tie_table(primary, slice(None)),
        "Table_S09_tie_ranges_by_parity": by_parity,
        "Fig_S03_seed_differences": pd.DataFrame([
            (seed + 1, rule, *seed_delta[seed, k])
            for seed in range(20) for k, rule in enumerate(RULES)
        ], columns=["seed", "rule", *METRICS]),
    }


def run(smoke=False, output=None):
    people, reference = read_inputs()
    artwork = [] if smoke else figure_paths(reference)
    members, sizes, repetitions = draw_groups(len(people), smoke)
    result = evaluate(people, members)
    validation = {}
    with np.load(SOURCE / "reference.npz") as expected:
        rows = (
            (sizes - settings.GROUP_SIZES[0]) * settings.REPETITIONS + repetitions
            if smoke else slice(None)
        )
        for field, key in [("temperatures", "temperatures"), ("values", "welfare"),
                           ("H", "heterogeneity"), ("tie_count", "tie_count")]:
            actual, target = result[field], expected[key][rows]
            np.testing.assert_allclose(actual, target, rtol=0, atol=1e-12, err_msg=key)
            validation[key] = float(np.abs(actual - target).max())
    if not smoke:
        verify_membership(members, reference)
    folder = output or ROOT / "outputs/reference" / ("smoke" if smoke else "results")
    folder.mkdir(parents=True, exist_ok=True)
    quintiles = heterogeneity_quintiles(sizes, repetitions, result["H"])
    pareto = non_dominated(result["values"])
    groups = pd.DataFrame(dict(
        group_size=np.repeat(sizes, len(RULES)), repetition=np.repeat(repetitions, len(RULES)),
        quintile=np.repeat(quintiles, len(RULES)), heterogeneity_c=np.repeat(result["H"], len(RULES)),
        rule=np.tile(RULES, len(sizes)), temperature_c=result["temperatures"].ravel(),
        tie_count=result["tie_count"].ravel(), tied_temperature_span_c=result["span"].ravel(),
        non_dominated=pareto.ravel(),
    ))
    for index, metric in enumerate(METRICS):
        groups[metric] = result["values"][:, :, index].ravel()
        groups[metric + "_tied_min"] = result["low"][:, :, index].ravel()
        groups[metric + "_tied_max"] = result["high"][:, :, index].ravel()
    tables = dict(groups=groups, overall=rule_table(result),
                  **stratified_tables(sizes, quintiles, result, pareto))
    tables["desired_setpoint_distribution"] = people.representative_c.value_counts().sort_index().rename("frequency").rename_axis("desired_c").reset_index()
    averages = result["values"].mean(axis=0)
    displayed = np.arange(2, 9)
    tables["pairwise_frontiers"] = pd.DataFrame(dict(
        rule=np.asarray(RULES)[displayed],
        **{metric: averages[displayed, index] for index, metric in enumerate(METRICS)},
        efficiency_equity=non_dominated(averages[displayed][:, [0, 1]]),
        efficiency_equality=non_dominated(averages[displayed][:, [0, 2]]),
        equity_equality=non_dominated(averages[displayed][:, [1, 2]]),
    ))
    if not smoke:
        tables["epsilon_assignment"], tables["epsilon_frontier"], tables["exchange_ratios"] = epsilon_tables(people, members, result)
        assignment = tables["epsilon_assignment"]
        conventional = assignment[list(RULES[:4])]
        mode_rows = conventional.idxmax()
        modes = np.column_stack([assignment.loc[mode_rows, "epsilon"], conventional.max()])
        saved_figure_data = reference["figure_data"]
        np.testing.assert_allclose(modes, saved_figure_data["conventional_epsilon_modes"], rtol=0, atol=1e-12)
        exchange = tables["exchange_ratios"].drop(columns=["epsilon_start", "epsilon_end"])
        np.testing.assert_array_equal(exchange.round(3), saved_figure_data["exchange_ratios_rounded"])
        rates = tables["group_characteristics_and_nondominance"][list(RULES)]
        np.testing.assert_array_equal((rates <= .5).sum(), saved_figure_data["dominated_cells"])
        tables.update(supplementary_tables(people, members, sizes, result, reference))
        figures = folder / "figures"
        figures.mkdir(exist_ok=True)
        for source in artwork:
            copyfile(source, figures / source.name)
    for name, table in tables.items():
        table.to_csv(folder / f"{name}.tsv", sep="\t", index=False)
    cohort = cohort_tables(people, reference["demographic_summary"])
    (folder / "cohort.json").write_text(json.dumps(cohort, indent=2, default=float) + "\n", encoding="utf-8")
    report = dict(status="PASS", edition=reference["edition"], participants=len(people), groups=len(members),
                  decisions=len(groups), max_absolute_reference_difference=validation,
                  figures=0 if smoke else len(MAIN_FIGURES),
                  supplementary_figures=0 if smoke else len(SUPPLEMENTARY_FIGURES))
    (folder / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
