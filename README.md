# Shared-setpoint decisions in multi-occupant thermal environments

*Selecting a shared setpoint in multi-occupant thermal environments: An Atkinson-based framework for adjustable welfare priorities*

This repository accompanies the second revision (R2). The study compares nine rules on 2,400 synthetic groups of 3–10 occupants drawn from 125 participants. The Atkinson parameter ε governs how much weight the decision gives to occupants with low thermal utility. The reported outcomes are efficiency (mean utility), equity (minimum utility) and equality (one minus the Gini coefficient).

## Reproduce the published examples

Use Python 3.11 in a fresh virtual environment. Run these commands from the repository root.

```bash
python -m pip install -r requirements.txt
python reproduce_r2.py
python -m unittest discover -s tests -v
```

The public run verifies the R2 archive, regenerates the seven-rule Fig. 7 series and their mean within-group ranges, checks tie policies and a temperature-grid example, and solves Table S11. For the corrected PMV comparator and participant resampling, see [authorized inputs](revision/README.md#authorized-inputs).

## Find a result

| Manuscript | Data and calculation |
|---|---|
| Figs. 1–3 | Framework, experimental protocol and measurement schedule in the manuscript |
| Figs. 4–5 | [Desired setpoints and group heterogeneity](revision_code/supplement.py), [40 group cells](revision/pmv/fig9_cells.tsv) |
| Fig. 6 | [Nine-rule distribution summaries](revision/pmv/fig6_overall.tsv) |
| Fig. 7 | [Plot data](revision/fig7/figure_data.tsv) and [editable figure](revision/fig7/Fig.7.svg) |
| Figs. 8–9 | [Nearest ε](revision/pmv/fig8_epsilon_assignment.tsv) and [non-dominance by cell](revision/pmv/fig9_cells.tsv) |
| Fig. 10 | [Pairwise frontiers](revision/ties/fig10a_frontiers.tsv) and [exchange ratios](revision/ties/fig10b_exchange.tsv), policy `random` |
| Fig. 11, Note S1 and Table S11 | [Two operator choices](operator_example.py) and [operator console](https://github.com/gunkuk/Normatively-Parameterized_Shared-Setpoint_Decision_Model/tree/codex/npsdm-operator-app/app) |
| Tables S1–S3 | [PMV settings](model/npsdm/settings.py), [metabolic rates](model/npsdm/metabolic_rate.py), [coverage bands](revision_code/supplement.py) and [group seeds](model/npsdm/sampling.py) |
| Table S4 and Fig. S3 | [20 redraw summaries](revision/pmv/sm5_seed_variability.tsv) and [deviations](revision/pmv/sm_fig1_seed_differences.tsv) |
| Figs. S1–S2 | [Response processing](revision/cohort/conditions.tsv) and [distribution calculations](revision_code/supplement.py) |
| Table S5 and Fig. S4 | [Means and intervals](revision/bootstrap/A1_overall_welfare.tsv) and [paired contrasts](revision/bootstrap/A2_pairwise_differences.tsv) |
| Tables S6 and S9 | [Overall and parity-specific ties](revision/ties/tables_S6_S7.tsv), panels all, odd and even |
| Table S7 and Figs. S5–S6 | [Residual ties](revision/ties/tie_frequency.tsv), [welfare](revision/ties/fig6_summary.tsv) and [exchange ratios](revision/ties/fig10b_exchange.tsv) |
| Table S8 | [Rule ranks at widths 4, 6 and 8 °C](revision/pmv/sm4_width_ranks.tsv) |
| Table S10 | [Nine outputs and 211 temperature candidates](revision/pareto/B1_rule_vs_grid_pareto.tsv) |

## Operator choices

Run `python operator_example.py --choices AB` for the two strict preferences in Note S1. Option A is 22 °C and B is 23 °C. The two indifference points are approximately 3.40286 and 1.72591. Of the five representative rules, only ε = 2 satisfies both choices. The current group receives 23.6 °C. Try AA, BA or BB to change the answers. The second question in the paper is a fixed follow-up. The console selects subsequent questions adaptively.

## Data and citation

The [analysis notes](revision/README.md) describe input formats, the corrected PMV calculation and the participant-linked files required for independent replay. Cite the manuscript by its title above and include the Git commit used for the analysis. The study uses the [MIT code license](LICENSE) and [CC BY 4.0 data license](LICENSE-DATA).

## Historical reproduction

The following commands use the original metabolic inputs and numbering from R1.


The package regenerates 2,400 synthetic occupant groups from the 125-person analytic cohort and evaluates nine decision rules, yielding 21,600 group-level decisions. The full run checks group membership, setpoints, welfare scores, and optimal-tie counts against reference arrays. It also checks Fig. 10b trade-off ratios and the supplementary Table S7 tie summaries at their reported precision.

### Run

Use Python 3.10 or later. Run these commands from the extracted directory.

```bash
python -m pip install -r requirements.txt
python run_npsdm.py --verify-input
python -m unittest discover -s tests -v
python run_npsdm.py --smoke
python run_npsdm.py --full
```

`--smoke` checks six groups. `--full` writes the result tables, verification report, and a copy of the supplied figures to `outputs/results/`. The figure files are the submitted PNG artwork, including the supplementary figure embedded in the submitted supplement.

| Manuscript item | Generated output |
| --- | --- |
| Section 4.1 and Fig. 4 | `cohort.json`, `desired_setpoint_distribution.tsv` |
| Figs. 5–7 and 9 | `overall.tsv`, `group_size.tsv`, `heterogeneity_quintile.tsv`, `group_characteristics_and_nondominance.tsv` |
| Fig. 8 | `epsilon_assignment.tsv` |
| Fig. 10 | `pairwise_frontiers.tsv`, `epsilon_frontier.tsv`, `exchange_ratios.tsv` |
| Tables S2–S7 and Fig. S1 | `sm_*.tsv` |

### Inputs

`data/submission/observations.csv` provides ordered participant slots, desired-setpoint and filled observations, a no-change response mask, and normalized metabolic rates for the PMV comparator. Participant identities, individual demographics, and physiological traces are outside the package. The reference files hold input and figure checksums, reference results, and aggregate cohort descriptors.

The PMV comparator uses equal air and mean radiant temperatures, 50% relative humidity, 0.2 m/s air speed and 0.6 clo. The normalized metabolic inputs retain the submitted analysis's derivation, which used sex-specific offsets of +5 for female and −161 for male in the basal metabolic rate calculation. This is the reverse of the conventional offsets.
