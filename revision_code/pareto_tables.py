"""Publish deterministic Experiment B tables from verified numerical checkpoints."""
from collections import Counter
import json

import numpy as np
import pandas as pd

RULE_NAMES = ["PMV", "Threshold Coverage", "Mean", "Median", "Atkinson ε=0",
              "Atkinson ε=0.5", "Atkinson ε=1", "Atkinson ε=2", "Atkinson ε=∞"]
METRICS = ["Efficiency", "Equity", "Equality"]


def describe(x):
    q1, median, q3 = np.quantile(x, [.25, .5, .75])
    return dict(Mean=float(np.mean(x)), SD=float(np.std(x, ddof=1)), Minimum=float(np.min(x)),
                Q1=q1, Median=median, Q3=q3, Maximum=float(np.max(x)))


def percentage(n, denominator):
    return 100 * n / denominator


def join(values):
    return ";".join(map(str, values))


def ranges(mask, values):
    """Encode runs on the declared grid, with infinity represented separately."""
    ids = np.flatnonzero(mask)
    runs = np.split(ids, np.flatnonzero(np.diff(ids) != 1) + 1)
    result = []
    for run in runs:
        if not len(run):
            continue
        if np.isinf(values[run[-1]]):
            run = run[:-1]
            suffix = ["inf"]
        else:
            suffix = []
        if len(run):
            first, last = values[run[0]], values[run[-1]]
            result.append(f"{first:g}" if len(run) == 1 else f"{first:g}..{last:g}")
        result.extend(suffix)
    return ";".join(result)


def classes(values, tol):
    equivalent = (abs(values[:, None, :] - values[None, :, :]) <= tol).all(axis=-1)
    # Within observed frontiers every equivalence class is pairwise equivalent.
    representatives = np.argmax(equivalent, axis=1)
    np.testing.assert_array_equal(equivalent, representatives[:, None] == representatives[None, :])
    return np.unique(representatives).size


def publish(here, membership, groups, desired, result, data, grid, eps, anchors, tol):
    tables = here / "tables"
    detail = here / "_internal/results"

    def save(rows, path, **kwargs):
        pd.DataFrame(rows).to_csv(path, sep="\t", index=False, lineterminator="\n", **kwargs)

    ng = len(groups)
    nine, full = data["nine"], data["full"]
    membership = membership.copy()
    membership.insert(0, "Group ID", [f"N{n:02d}-R{r:03d}" for n, r in zip(result.N, result.rep)])
    for n, frame in membership.groupby("group_size"):
        order = frame.assign(H=result.H[frame.index]).sort_values(["H", "repetition"]).index
        membership.loc[order, "Heterogeneity quintile"] = np.repeat(np.arange(1, 6), 60)
    membership["Desired setpoints (°C)"] = [join(desired[g].astype(int)) for g in groups]
    membership["Heterogeneity (°C)"] = result.H
    save(membership, detail / "group_membership.tsv")
    ids = membership["Group ID"].tolist()
    desired_text = membership["Desired setpoints (°C)"].tolist()

    b1 = []
    rules = []
    witnesses = []
    for j, rule in enumerate(RULE_NAMES):
        a, b = int(nine[:, j].sum()), int(full[:, j].sum())
        b1.append([rule, a, percentage(a, ng), b, percentage(b, ng), a-b, percentage(a-b, ng)])
        for i in range(ng):
            temp = result.temperatures[i, j]
            value = result.values[i, j]
            rules.append([ids[i], rule, temp, *value, data["on_grid"][i, j], nine[i, j], full[i, j]])
            if nine[i, j] and not full[i, j]:
                w = data["witness"][i, j]
                assert w >= 0
                better = data["welfare"][i, w]
                diff = better - value
                assert np.all(diff >= -tol) and np.any(diff > tol)
                witnesses.append([ids[i], result.N[i], desired_text[i], rule, temp, grid[w],
                                  *value, *better, *diff])
    b1_columns = ["Rule", "Nine-rule groups", "Nine-rule (%)", "Full-grid groups", "Full-grid (%)",
                  "Decrease (groups)", "Decrease (percentage points)"]
    save(pd.DataFrame(b1, columns=b1_columns), tables / "B1_rule_vs_grid_pareto.tsv")
    rule_columns = ["Group ID", "Rule", "Selected (°C)", *METRICS, "On grid", "Nine-rule ND", "Full-grid ND"]
    save(pd.DataFrame(rules, columns=rule_columns), detail / "rule_outputs.tsv")
    save(pd.DataFrame(witnesses, columns=["Group ID", "Group size", "Desired setpoints (°C)", "Rule",
         "Selected (°C)", "Dominating (°C)", *[f"{prefix} {m}" for prefix in
         ("Selected", "Dominating", "Change in") for m in METRICS]]), detail / "dominance_witnesses.tsv")

    retain_any = np.zeros((ng, len(eps)), dtype=bool)
    retain_all = np.zeros_like(retain_any)
    frontier_data, compatibility, mapping, partitions, epsilon_optima = [], [], [], [], []
    maximin_unique, utilitarian_exclusions_equal = 0, 0
    selected = {}
    for i in range(ng):
        frontier = data["frontier"][i]
        values = data["welfare"][i]
        optimal = np.unpackbits(data["optimal"][i], axis=1, count=len(grid)).astype(bool)
        compatible = optimal[:, frontier]
        retain_any[i] = compatible.any(axis=1)
        retain_all[i] = ~optimal[:, ~frontier].any(axis=1)
        assert np.all(retain_any[i] | ~retain_all[i])
        assert np.array_equal(retain_any[i], optimal[:, frontier].sum(1) > 0)
        assert np.array_equal(retain_all[i], optimal[:, frontier].sum(1) == optimal.sum(1))
        ft = np.flatnonzero(frontier)
        nclasses = classes(values[frontier], tol)
        n_intervals = 1 + np.count_nonzero(np.diff(ft) > 1)
        frontier_data.append([ids[i], len(ft), nclasses, grid[ft[0]], grid[ft[-1]],
                              (ft[-1] - ft[0])/10, n_intervals, len(ft) > nclasses])
        counts = compatible.sum(0)
        runs = compatible[0].astype(int) + (compatible[1:] & ~compatible[:-1]).sum(0)
        # Separately count finite gaps to avoid treating the jump to infinity as a finite gap.
        finite_runs = compatible[0].astype(int) + (compatible[1:-1] & ~compatible[:-2]).sum(0)
        packed = data["optimal"][i]
        _, first, inverse, frequencies = np.unique(packed, axis=0, return_index=True,
                                                   return_inverse=True, return_counts=True)
        partition_rows = []
        for j, k in enumerate(first):
            eps_set = ranges(inverse == j, eps)
            temperatures = ranges(optimal[k], grid)
            partition_rows.append([ids[i], frequencies[j], eps_set, int(optimal[k].sum()), temperatures])
        partitions.extend(partition_rows)
        maximin_unique += int(optimal[-1].sum() == 1)
        if optimal[-1].sum() == 1:
            assert frontier[optimal[-1]].all()
        for j, k in enumerate(first):
            assert np.all(packed[inverse == j] == packed[k])
        if not retain_all[i, 0]:
            for t in np.flatnonzero(optimal[0] & ~frontier):
                diff = values - values[t]
                dom = np.all(diff >= -tol, axis=1) & np.any(diff > tol, axis=1)
                assert dom.any() and np.all(abs(diff[dom, 0]) <= tol + 1e-14)
                utilitarian_exclusions_equal += 1
        mapping.append([ids[i], (counts == 0).sum(), (counts == 1).sum(), (counts > 1).sum(),
                        (runs > 1).sum(), (finite_runs > 1).sum(), len(first),
                        frequencies[frequencies > 1].sum(), (optimal.sum(1) > 1).sum()])
        for j, t in enumerate(ft):
            mask = compatible[:, j]
            compatibility.append([ids[i], grid[t], *values[t], counts[j], runs[j], finite_runs[j], ranges(mask, eps)])
        flags = {
            "One non-dominated temperature": len(ft) == 1,
            "Multiple non-dominated temperatures": len(ft) > 1,
            "Temperature compatible with multiple ε values": (counts > 1).any(),
            "All ε values retained (any)": retain_any[i].all(),
            "All ε values retained (all)": retain_all[i].all(),
            "At least one ε excluded (any)": not retain_any[i].all(),
            "At least one ε excluded (all)": not retain_all[i].all(),
            "No tested ε for at least one frontier temperature": (counts == 0).any(),
            "Exactly one tested ε for at least one frontier temperature": (counts == 1).any(),
            "Disconnected finite-grid compatibility": (finite_runs > 1).any(),
            "Equivalent frontier welfare at distinct temperatures": len(ft) > nclasses,
        }
        for case, flag in flags.items():
            if flag and case not in selected:
                selected[case] = i
                epsilon_optima.append([case, ids[i], desired_text[i], ranges(frontier, grid),
                    ranges(retain_any[i], eps), ranges(retain_all[i], eps), len(ft), len(first)])
    frontier_columns = ["Group ID", "Frontier temperatures", "Distinct frontier welfare vectors",
                        "Minimum frontier (°C)", "Maximum frontier (°C)", "Span (°C)",
                        "Contiguous intervals", "Equivalent frontier temperatures"]
    fd = pd.DataFrame(frontier_data, columns=frontier_columns)
    save(fd, detail / "frontier_by_group.tsv")
    mapping_columns = ["Group ID", "Temperatures with zero ε", "Temperatures with one ε",
                       "Temperatures with multiple ε", "Temperatures with disconnected grid compatibility",
                       "Temperatures with disconnected finite-grid compatibility", "Distinct optimal sets",
                       "ε sharing optimal sets", "ε with multiple optimal temperatures"]
    mp = pd.DataFrame(mapping, columns=mapping_columns)
    save(mp, detail / "mapping_by_group.tsv")
    save(pd.DataFrame(compatibility, columns=["Group ID", "Temperature (°C)", *METRICS, "Compatible ε",
         "Runs (tested grid)", "Runs (finite grid)", "Compatible ε grid runs"]), detail / "frontier_compatibility.tsv")
    save(pd.DataFrame(partitions, columns=["Group ID", "Identical-set ε count", "ε grid runs",
         "Optimal temperature count", "Optimal temperature grid runs"]), detail / "optimal_sets.tsv")

    b2 = []
    strata = {"All": np.ones(ng, dtype=bool)}
    strata.update({f"N={n}": result.N == n for n in range(3, 11)})
    strata.update({f"Q{q}": membership["Heterogeneity quintile"].to_numpy() == q for q in range(1, 6)})
    for label, mask in strata.items():
        for metric in frontier_columns[1:-1]:
            b2.append(dict(Stratum=label, Statistic=metric, Groups=int(mask.sum()), **describe(fd.loc[mask, metric])))
    save(b2, tables / "B2_frontier_characteristics.tsv")
    distributions = []
    for metric in [*frontier_columns[1:], *mapping_columns[1:]]:
        source = fd if metric in fd else mp
        for value, count in sorted(Counter(source[metric]).items()):
            distributions.append([metric, value, count, percentage(count, ng)])
    save(pd.DataFrame(distributions, columns=["Metric", "Value", "Groups", "Percent"]),
         detail / "group_frequencies.tsv")

    b3 = []
    nt = len(compatibility)
    for metric in mapping_columns[1:6]:
        total, group = int(mp[metric].sum()), int((mp[metric] > 0).sum())
        b3.extend([[metric, "Frontier temperature", total, nt, percentage(total, nt)],
                   [metric, "Group with ≥1 such temperature", group, ng, percentage(group, ng)]])
    for metric in mapping_columns[-2:]:
        total, group = int(mp[metric].sum()), int((mp[metric] > 0).sum())
        b3.extend([[metric, "Group × ε", total, ng*len(eps), percentage(total, ng*len(eps))],
                   [metric, "Group with ≥1 such ε", group, ng, percentage(group, ng)]])
    save(pd.DataFrame(b3, columns=["Metric", "Unit", "Count", "Denominator", "Percent"]),
         tables / "B3_temperature_epsilon_mapping.tsv")

    b4, retention_groups = [], pd.DataFrame({"Group ID": ids})
    for scope, indices in (("Five anchors", anchors), ("Full grid", np.arange(len(eps)))):
        for label, mask in (("Any", retain_any), ("All", retain_all)):
            k = len(indices)
            kept = mask[:, indices].sum(1)
            retention_groups[f"{scope} {label} retained"] = kept
            row = dict(Domain=scope, Screening=label, Candidates=k, Groups=ng,
                **{f"Retained {key}": v for key, v in describe(kept).items()})
            row.update({"Mean excluded": float((k-kept).mean()), "Mean retention (%)": percentage(kept.mean(), k)})
            for outcome, category in (("All retained", kept == k), ("Exactly one retained", kept == 1),
                                      ("Multiple retained", kept > 1), ("None retained", kept == 0)):
                row[f"{outcome} (groups)"] = int(category.sum())
                row[f"{outcome} (%)"] = percentage(category.sum(), ng)
            b4.append(row)
    save(b4, tables / "B4_epsilon_retention.tsv")
    save(retention_groups, detail / "retention_by_group.tsv")
    b5 = [{"ε": "inf" if np.isinf(x) else f"{x:g}", "Anchor": j in anchors,
           "Any (groups)": int(a), "Any (%)": percentage(a, ng),
           "All (groups)": int(b), "All (%)": percentage(b, ng)}
          for j, (x, a, b) in enumerate(zip(eps, retain_any.sum(0), retain_all.sum(0)))]
    save(b5, tables / "B5_epsilon_specific_membership.tsv")
    save(pd.DataFrame(epsilon_optima, columns=["Case", "Group ID", "Desired setpoints (°C)", "Frontier grid runs",
         "Any retained ε grid runs", "All retained ε grid runs", "Frontier temperatures", "Distinct optimal sets"]),
         tables / "B6_representative_examples.tsv")

    with (detail / "group_grid_and_optima.npz").open("wb") as stream:
        np.savez_compressed(stream, group_id=np.array(ids), temperatures_C=grid, epsilon=eps,
                            retain_any=retain_any, retain_all=retain_all, **data)
    summary = dict(frontier_temperatures=nt, frontier_single=int((fd["Frontier temperatures"] == 1).sum()),
        frontier_equivalent_groups=int(fd["Equivalent frontier temperatures"].sum()),
        maximin_unique=maximin_unique, utilitarian_dominated_tied_temperatures=utilitarian_exclusions_equal,
        floor_only_frontier_temperatures=int(np.count_nonzero(data["frontier"] &
            (abs(data["welfare"][:, :, 0] - .001) <= tol))),
        floor_only_frontier_groups=int(np.count_nonzero(np.any(data["frontier"] &
            (abs(data["welfare"][:, :, 0] - .001) <= tol), axis=1))),
        witnesses=len(witnesses), selected_examples={k: ids[i] for k, i in selected.items()},
        epsilon_set_counts=describe(mp["Distinct optimal sets"]))
    (detail / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    return list(selected.values())
