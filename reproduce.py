#!/usr/bin/env python
"""Verify the public evidence or reproduce it using authorized study inputs."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from npsdm import submission  # noqa: E402
from npsdm.adapter import SOURCE, checksum  # noqa: E402
from npsdm.interpreter import METRICS, RULES, evaluate  # noqa: E402
from npsdm.sampling import draw_groups, heterogeneity_quintiles  # noqa: E402
from npsdm.utility import thermal_utility  # noqa: E402
from analysis import fig7, pareto, pareto_tables, sensitivity  # noqa: E402

ARCHIVE = ROOT / "results"


def table(path):
    return pd.read_csv(ARCHIVE / path, sep="\t")


def matches(actual, expected):
    pd.testing.assert_frame_equal(actual, expected, check_dtype=False, rtol=0, atol=1e-12)


def verify_public(people, groups, sizes, repetitions):
    contract = json.loads((ARCHIVE / "manifest.json").read_text(encoding="utf-8"))
    expected = contract["sha256"]
    actual = {p.relative_to(ROOT).as_posix(): checksum(p) for p in ARCHIVE.rglob("*")
              if p.is_file() and p.name not in {"manifest.json", "README.md"}}
    if actual != expected:
        raise ValueError("Public archive does not match the manifest")
    rows = table("supplementary/response_sensitivity/conditions.tsv")
    assert len(rows) == 8 and set(rows.participants) == {62, 125}
    trade = table("supplementary/response_sensitivity/atkinson_tradeoff.tsv")
    assert len(trade) == 40 and (trade.delta_efficiency < 0).all() and (trade.delta_equity > 0).all()
    counts = table("supplementary/Table_S10_pareto.tsv")
    np.testing.assert_array_equal(counts["Nine-rule groups"], [94, 1372, 2117, 2084, 1913, 2155, 2161, 2170, 2400])
    np.testing.assert_array_equal(counts["Full-grid groups"], [75, 1322, 2117, 2082, 1913, 2155, 2161, 2170, 2400])
    contrasts = table("supplementary/Table_S05b_differences.tsv")
    assert len(contrasts) == 108
    matches(fig7.figure_data(table("supplementary/bootstrap/group_characteristics.tsv")), table("manuscript/Fig_07_series.tsv"))
    d = people.representative_c.to_numpy()[groups[0]]
    utility = thermal_utility(pareto.GRID[:, None], d, 6)
    values = pareto.metrics(utility)
    pareto.direct_check(utility, values, submission.non_dominated(values), pareto.stable_optima(utility))
    baseline = evaluate(people, groups)
    quintiles = heterogeneity_quintiles(sizes, repetitions, baseline["H"])
    plotted = baseline["values"][:, 2:]
    expected_figure = table("manuscript/Fig_07_series.tsv")
    for row in expected_figure.itertuples():
        selected = plotted[(sizes if row.axis == "N" else quintiles) == row.level]
        metric = METRICS.index(row.metric.lower())
        target = (np.ptp(selected[:, :, metric], axis=1).mean() if row.series == "Range 7"
                  else selected[:, fig7.RULES.index(row.series), metric].mean())
        np.testing.assert_allclose(target, row.value, rtol=0, atol=1e-12)
    alternate, ties = sensitivity.alternative_ties(people, groups, baseline)
    assert ties == {1: [1481, 337], 4: [621, 5]}
    reference = table("manuscript/Fig_10b_ratios.tsv")
    for policy, values in (("random", baseline["values"]), ("max_min_then_random", alternate)):
        np.testing.assert_allclose(sensitivity.exchange(values),
                                   reference[reference.policy == policy].iloc[:, 2:].to_numpy(), rtol=0, atol=1e-12)


def load_rates(people, path):
    rates = pd.read_csv(path, float_precision="round_trip")
    if list(rates) != ["slot", "met"] or rates.slot.tolist() != people.subject.tolist():
        raise ValueError("Expected slot,met with one row per eligible slot in release order")
    if not rates.met.between(.8, 2).all():
        raise ValueError("Invalid metabolic rate")
    return people.assign(met=rates.met.to_numpy())


def reproduce_private(people, groups, sizes, repetitions, options):
    revised = load_rates(people, options.rates)
    result = evaluate(revised, groups)
    matches(submission.rule_table(result), table("manuscript/Fig_06_welfare.tsv"))
    desired = revised.representative_c.to_numpy()
    data = [pareto.calculate(desired[group], result["temperatures"][i], result["values"][i],
                             result["tie_count"][i]) for i, group in enumerate(groups)]
    packed = {field: np.stack([row[field] for row in data]) for field in data[0]}
    for i in (0, 299, 599, 900, 1499, 2399):
        utility = thermal_utility(pareto.GRID[:, None], desired[groups[i]], 6)
        optimal = np.unpackbits(packed["optimal"][i], axis=1, count=len(pareto.GRID)).astype(bool)
        pareto.direct_check(utility, packed["welfare"][i], packed["frontier"][i], optimal)
    output = ROOT / "outputs/authorized"
    (output / "tables").mkdir(parents=True, exist_ok=True)
    (output / "_internal/results").mkdir(parents=True, exist_ok=True)
    members = pd.DataFrame({"group_size": sizes, "repetition": repetitions})
    wrapped = SimpleNamespace(N=sizes, rep=repetitions, **result)
    pareto_tables.publish(output, members, groups, desired, wrapped, packed, pareto.GRID,
                          pareto.EPS, pareto.ANCHORS, pareto.TOL)
    files = sorted((output / "tables").glob("*.tsv"))
    if len(files) != 6:
        raise ValueError("Expected six Pareto tables")
    for path in files:
        actual = pd.read_csv(path, sep="\t")
        if path.name == "representative_examples.tsv":
            actual = actual.drop(columns=["Group ID"])
        folder = "supplementary" if path.name == "Table_S10_pareto.tsv" else "supplementary/pareto"
        matches(actual, table(f"{folder}/{path.name}"))
    if options.historical_slots or options.screening_observations:
        if options.screening_observations:
            roster = sensitivity.historical_screen(pd.read_csv(options.screening_observations))
        else:
            roster = pd.read_csv(options.historical_slots).slot.tolist()
        if len(set(roster)) != 62 or len(roster) != 62 or not set(roster) <= set(people.subject):
            raise ValueError("Expected the 62 distinct historically retained slots")
        observations = pd.read_csv(SOURCE / "observations.csv", keep_default_na=False)
        details, tradeoffs = sensitivity.cohort_tables(revised, observations, roster)
        matches(details, table("supplementary/response_sensitivity/all_rule_results.tsv")[details.columns])
        matches(tradeoffs, table("supplementary/response_sensitivity/atkinson_tradeoff.tsv")[tradeoffs.columns])
    if options.bootstrap_means:
        with np.load(options.bootstrap_means) as archive:
            if "welfare" in archive:
                saved = archive["welfare"]
            else:
                estimates = archive["mean"]
                np.testing.assert_equal(estimates.shape, (1001, 9, 3))
                np.testing.assert_allclose(estimates[0], result["values"].mean(axis=0), atol=1e-12, rtol=0)
                saved = estimates[1:]
        assert saved.shape == (1000, 9, 3) and np.isfinite(saved).all()
        labels = ["PMV", "Threshold Coverage", "Mean", "Median", *RULES[4:]]
        columns = ["Bootstrap_mean", "Bootstrap_SD", "Bootstrap_median", "Lower_95", "Upper_95"]
        def check_summary(row, values):
            low, median, high = np.quantile(values, [.025, .5, .975])
            np.testing.assert_allclose([values.mean(), values.std(ddof=1), median, low, high],
                                       row[columns].to_numpy(dtype=float), rtol=0, atol=1e-12)

        for _, row in table("supplementary/Table_S05a_welfare.tsv").query("Statistic == 'Mean'").iterrows():
            check_summary(row, saved[:, labels.index(row.Rule), METRICS.index(row.Measure.lower())])
        for _, row in table("supplementary/Table_S05b_differences.tsv").iterrows():
            values = saved[:, labels.index(row.Left)] - saved[:, labels.index(row.Right)]
            check_summary(row, values[:, METRICS.index(row.Measure.lower())])
        for index in (0, 499, 999):
            rng = np.random.default_rng(np.random.SeedSequence([20261028, index]))
            slots = rng.choice(len(revised), len(revised), replace=True)
            means = []
            for draw in range(5):
                positions, _, _ = draw_groups(len(slots), seed=f"bootstrap:{index}:{draw}")
                sampled = [slots[group] for group in positions]
                means.append(evaluate(revised, sampled)["values"].mean(axis=0))
            np.testing.assert_allclose(np.mean(means, axis=0), saved[index], rtol=0, atol=1e-12)
        np.savez_compressed(output / "figS4.npz", welfare=saved)
        interval = np.quantile(saved[:, 8] - saved[:, 4], [.025, .975], axis=0)
        np.testing.assert_allclose(interval, [
            [-0.037400403474699334, 0.10315801180555521, 0.02853257950321999],
            [-0.0259922098101277, 0.13766323888889115, 0.039683671664602994],
        ], rtol=0, atol=1e-12)
    print("PASS: corrected PMV and Table S10 and grid diagnostics")
    if options.historical_slots or options.screening_observations:
        print("PASS: all eight cohort conditions")
    if options.bootstrap_means:
        print("PASS: 1,000 saved means and three participant resamples replayed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rates", type=Path, help="Authorized slot,met CSV")
    screening = parser.add_mutually_exclusive_group()
    screening.add_argument("--historical-slots", type=Path, help="Authorized CSV with the 62-slot roster")
    screening.add_argument("--screening-observations", type=Path, help="Authorized input for historical screening")
    parser.add_argument("--bootstrap-means", type=Path, help="Authorized NPZ with 1,000 replicate means")
    parser.add_argument("--render-fig7", type=Path, help="Render Fig. 7 to a supplied SVG or PNG path")
    options = parser.parse_args()
    if (options.historical_slots or options.screening_observations or options.bootstrap_means) and not options.rates:
        parser.error("Screening and bootstrap options require --rates")
    people, _, reference = submission.load_inputs()
    groups, sizes, repetitions = draw_groups(len(people))
    submission.verify_membership(groups, reference)
    verify_public(people, groups, sizes, repetitions)
    from scripts.operator_example import render_demo
    page = ARCHIVE / "manuscript/Fig_11.html"
    if page.read_text(encoding="utf-8") != render_demo():
        raise ValueError("Fig. 11 is stale. Regenerate it with scripts/operator_example.py --html.")
    from scripts.operator_example import run
    thresholds, selected = run()
    np.testing.assert_allclose(thresholds, [3.40, 1.73], atol=.005, rtol=0)
    if selected != {2}:
        raise ValueError("Table S11 rule selection changed")
    print("PASS: Fig. 11, Table S11, public archive, Fig. 7 data, public Pareto smoke and tie-policy checks")
    if options.render_fig7:
        options.render_fig7.parent.mkdir(parents=True, exist_ok=True)
        fig7.render(table("manuscript/Fig_07_series.tsv"), options.render_fig7)
    if options.rates:
        reproduce_private(people, groups, sizes, repetitions, options)


if __name__ == "__main__":
    main()
