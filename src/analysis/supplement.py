"""Recompute the sensitivity tables and the data behind Figs. S3 and S5."""
from pathlib import Path

import numpy as np
import pandas as pd
from npsdm import submission
from npsdm.adapter import SOURCE
from npsdm.sampling import heterogeneity_quintiles
from analysis import sensitivity

from npsdm.interpreter import METRICS, RULES, evaluate
from npsdm.sampling import draw_groups, group_seed
from npsdm.rules import TOL


def verify(people, groups, sizes, repetitions, result, table):
    output = Path(__file__).resolve().parents[2] / "outputs/authorized"
    output.mkdir(exist_ok=True, parents=True)
    people.representative_c.value_counts().sort_index().to_csv(output / "fig4.csv")
    np.testing.assert_allclose(submission.rule_table(result).iloc[:, 2:], table("manuscript/Fig_06_welfare.tsv").iloc[:, 2:], atol=1e-12, rtol=0)
    observations = pd.read_csv(SOURCE / "observations.csv", keep_default_na=False).set_index("slot")
    responses = observations.loc[people.subject, "reported_c"]
    desired = np.array([sensitivity.representative([float(x) for x in row.split(";") if x != "NA"], "mean_rounded")
                        for row in responses])
    numerical = evaluate(people.assign(representative_c=desired), groups)
    for label, temperatures, run in (("filled", people.representative_c.to_numpy(), result),
                                     ("direct", desired, numerical)):
        submission.rule_table(run).to_csv(output / f"figS1_{label}.csv", index=False)
        ranges = [np.ptp(temperatures[group]) for group in groups]
        worst = np.stack([abs(row[:, None] - temperatures[group]).max(axis=1)
                          for group, row in zip(groups, run["temperatures"])])
        pd.DataFrame(worst, columns=RULES).assign(group_range=ranges).to_csv(output / f"figS2_{label}.csv", index=False)
        pd.Series(temperatures).value_counts().sort_index().to_csv(output / f"figS2_{label}_distribution.csv")
    np.testing.assert_allclose(np.quantile(numerical["values"][:, 1:, 1], .75, axis=0), 2 / 3)
    print("PASS: numerical-only equity quartiles", flush=True)
    assignment, frontier, exchange = submission.epsilon_tables(people, groups, result)
    np.testing.assert_allclose(assignment, table("manuscript/Fig_08_epsilon.tsv"), atol=1e-12, rtol=0)
    quintiles = heterogeneity_quintiles(sizes, repetitions, result["H"])
    strata = submission.stratified_tables(sizes, quintiles, result, submission.non_dominated(result["values"]))
    for key in ("group_size", "heterogeneity_quintile"):
        strata[key].drop(columns="mean_8_rule_gap").to_csv(output / f"strata_{key}.csv", index=False)
    desired_figure = table("manuscript/Fig_07_series.tsv")
    for row in desired_figure.itertuples():
        subset = result["values"][(sizes if row.axis == "N" else quintiles) == row.level, 2:, METRICS.index(row.metric.lower())]
        value = np.ptp(subset, axis=1).mean() if row.series == "Range 7" else subset[:, RULES[2:].index(row.series.lower() if row.series in ("Mean", "Median") else row.series)].mean()
        np.testing.assert_allclose(value, row.value, atol=1e-12, rtol=0)
    cells = strata["group_characteristics_and_nondominance"]
    np.testing.assert_allclose(cells, table("manuscript/Fig_09_group_cells.tsv"), atol=1e-12, rtol=0)
    cells.iloc[:, :4].to_csv(output / "fig5.csv", index=False)
    frontier.to_csv(output / "fig10a.csv", index=False)
    exchange.to_csv(output / "fig10b.csv", index=False)
    print("PASS: Figs. 6–9", flush=True)
    for panel, mask in (("all", sizes > 0), ("odd", sizes % 2 == 1), ("even", sizes % 2 == 0)):
        ties = submission.tie_table(result, mask)
        published = table("supplementary/Tables_S06_S09_ties.tsv").query("panel == @panel").dropna(subset=["tied_groups"])
        np.testing.assert_allclose(ties.set_index("rule").loc[published.rule].to_numpy(),
                                   published.iloc[:, 3:].to_numpy(), atol=1e-12, rtol=0)
    second, _ = sensitivity.alternative_ties(people, groups, result)
    third, counts = sensitivity.alternative_ties(people, groups, result, equality=True)
    for row in table("supplementary/Table_S07_tie_breaking.tsv").itertuples():
        np.testing.assert_equal(counts[RULES.index(row.rule)], [row.first_ties, row.residual_ties, row.equality_stage_residual_ties])
    summary = table("supplementary/Fig_S05_welfare.tsv")
    ratios = table("manuscript/Fig_10b_ratios.tsv")
    points = table("manuscript/Fig_10a_frontiers.tsv")
    frontiers = []
    policies = ("random", "max_min_then_random", "max_min_equality_then_random")
    for policy, scores in zip(policies, (result["values"], second, third), strict=True):
        stats = summary[summary.policy == policy]
        for name, values in zip(("mean", "median", "q25", "q75"), (scores.mean(axis=0), *np.quantile(scores, [.5, .25, .75], axis=0))):
            np.testing.assert_allclose(values.ravel(), stats[name], atol=1e-12, rtol=0)
        np.testing.assert_allclose(sensitivity.exchange(scores), ratios[ratios.policy == policy].iloc[:, 2:], atol=1e-12, rtol=0)
        for (x, y), rows in points[points.policy == policy].groupby(["x_metric", "y_metric"]):
            xy = scores.mean(axis=0)[2:, [METRICS.index(x), METRICS.index(y)]]
            np.testing.assert_allclose(xy, rows[["x", "y"]], atol=1e-12, rtol=0)
            np.testing.assert_array_equal(submission.non_dominated(xy), rows.nondominated)
            if policy in policies[1:]:
                plot = scores.mean(axis=0)[1:, [METRICS.index(x), METRICS.index(y)]]
                frontiers.extend((policy, x, y, rule, *pair, flag) for rule, pair, flag in
                                 zip(RULES[1:], plot, submission.non_dominated(plot)))
    complete = pd.DataFrame(frontiers, columns=points.columns)
    columns = ["policy", "x_metric", "y_metric", "rule"]
    expected = table("supplementary/Fig_S06a_frontiers.tsv")
    pd.testing.assert_frame_equal(complete.sort_values(columns).reset_index(drop=True),
                                  expected.sort_values(columns).reset_index(drop=True),
                                  atol=1e-12, rtol=0, check_dtype=False)
    panel = complete.loc[complete.policy == policies[1]].drop(columns="policy")
    coverage = panel[panel.rule == "coverage"]
    pairs = set(zip(coverage.loc[coverage.nondominated, "x_metric"], coverage.loc[coverage.nondominated, "y_metric"]))
    if pairs != {("efficiency", "equity"), ("efficiency", "equality")}:
        raise ValueError("Fig. S6 coverage membership changed")
    panel.to_csv(output / "figS6a.csv", index=False)
    print("PASS: Fig. 10 trade-offs, Tables S6, S7, S9 and Figs. S5–S6", flush=True)
    primary = result["values"].mean(axis=0)
    bands = []
    for band in (1, 2, 3):
        run = result if band == 2 else evaluate(people, groups, band=band)
        scores = run["values"][:, 1].mean(axis=0)
        count = (run["tie_count"][:, 1] > 1).sum()
        bands.append([band, *scores, count])
    pd.DataFrame(bands, columns=["band", *METRICS, "ties"]).to_csv(output / "S2.csv", index=False)
    pd.testing.assert_frame_equal(pd.read_csv(output / "S2.csv"), table("supplementary/Table_S02_threshold_coverage.tsv"),
                                  atol=1e-12, rtol=0, check_dtype=False)
    np.testing.assert_array_equal(np.round(bands, 3), [[1,.784,.491,.887,1088], [2,.775,.540,.903,1481], [3,.753,.542,.899,2043]])
    seeds = [(size, int((sizes == size).sum()), group_seed(size)) for size in np.unique(sizes)]
    pd.DataFrame(seeds, columns=["size", "groups", "seed"]).to_csv(output / "S3.csv", index=False)
    pd.testing.assert_frame_equal(pd.read_csv(output / "S3.csv"), table("supplementary/Table_S03_group_seeds.tsv"),
                                  atol=1e-12, rtol=0, check_dtype=False)
    print("PASS: S2 and S3 data exported", flush=True)

    ranks = table("supplementary/Table_S08_width_ranks.tsv")
    for width in (4, 6, 8):
        means = primary if width == 6 else evaluate(people, groups, width=width)["values"].mean(axis=0)
        diff = means[:, None, :] - means[None, :, :]
        rank = 1 + (diff < -TOL).sum(axis=1) + .5 * ((np.abs(diff) <= TOL).sum(axis=1) - 1)
        np.testing.assert_array_equal(rank, ranks.loc[ranks.W_C == width, list(METRICS)])

    replicas = []
    for seed in range(1, 21):
        members, _, _ = draw_groups(len(people), seed=seed)
        replicas.append(evaluate(people, members)["values"].mean(axis=0))
    expected = table("supplementary/Table_S04_seed_variability.tsv")
    differences = table("supplementary/Fig_S03_seed_differences.tsv")
    np.testing.assert_allclose(np.mean(replicas, axis=0).ravel(), expected["mean"], atol=1e-12, rtol=0)
    np.testing.assert_allclose(np.std(replicas, axis=0, ddof=1).ravel(), expected.sample_sd, atol=1e-12, rtol=0)
    np.testing.assert_allclose((replicas - primary).reshape(-1, 3), differences[list(METRICS)], atol=1e-12, rtol=0)
    print("PASS: S4, S8 and Fig. S3")
