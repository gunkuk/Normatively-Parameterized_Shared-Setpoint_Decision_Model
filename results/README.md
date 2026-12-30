# Reproducing the figures and tables

Browse [Figs. 1–11](manuscript/) and [Figs. S1–S6](supplementary/). Each TSV file contains a header row and tab-separated values. Use the figure or table number to locate the reported result. Commands below run from the repository root. Files generated with study inputs go to `outputs/authorized/`.

## Manuscript

| Item | Calculation or file |
|---|---|
| Figs. 1–3 | The manuscript describes the framework, experimental procedure and observation schedule. |
| Figs. 4–5 | [Setpoints and group heterogeneity](../src/analysis/supplement.py) produce `fig4.csv` and `fig5.csv`. |
| Fig. 6 | [Welfare](manuscript/Fig_06_welfare.tsv) across nine rules |
| Fig. 7 | [Series](manuscript/Fig_07_series.tsv) · [Editable SVG](manuscript/Fig_07.svg) · [Group characteristics](supplementary/bootstrap/group_characteristics.tsv) |
| Fig. 8 | [Epsilon](manuscript/Fig_08_epsilon.tsv) assignments |
| Fig. 9 | [Group cells](manuscript/Fig_09_group_cells.tsv) with non-dominance rates by size and heterogeneity |
| Fig. 10 | [Fig 10a frontiers](manuscript/Fig_10a_frontiers.tsv) · [Fig 10b ratios](manuscript/Fig_10b_ratios.tsv) under the random tie policy |
| Fig. 11 | [Published panels](manuscript/Fig.11.png) · [Offline demo](manuscript/Fig_11.html) · [Policy calculations](../scripts/operator_example.py) |

## Supplementary material

| Item | Calculation or file |
|---|---|
| Table S1 | [PMV settings](../src/npsdm/settings.py) and [metabolic rates](../src/npsdm/metabolic_rate.py) |
| Tables S2 and S3 | [Coverage bands](supplementary/Table_S02_threshold_coverage.tsv) and [sampling seeds](supplementary/Table_S03_group_seeds.tsv) |
| Table S4 and Fig. S3 | [Seed variability](supplementary/Table_S04_seed_variability.tsv) and [Seed differences](supplementary/Fig_S03_seed_differences.tsv) across 20 draws |
| Table S5 and Fig. S4 | [Welfare](supplementary/Table_S05a_welfare.tsv) · [Differences](supplementary/Table_S05b_differences.tsv) · [Participant bootstrap](supplementary/bootstrap/) |
| Tables S6 and S9 | [Tie ranges](supplementary/Tables_S06_S09_ties.tsv) with the overall, odd and even panels |
| Table S7 | [Tie breaking](supplementary/Table_S07_tie_breaking.tsv) after each successive criterion |
| Table S8 | [Width ranks](supplementary/Table_S08_width_ranks.tsv) for 4, 6 and 8 °C |
| Table S10 | [Table S10 pareto](supplementary/Table_S10_pareto.tsv) across nine rules and 211 candidates · [Grid analysis](supplementary/pareto/) |
| Table S11 and Note S1 | [Operator choices](../scripts/operator_example.py) with indifference points near 3.40 and 1.73 |
| Figs. S1–S2 | [Response sensitivity](supplementary/response_sensitivity/) and [numerical-only analysis](../src/analysis/supplement.py) |
| Fig. S5 | [Welfare](supplementary/Fig_S05_welfare.tsv) for three tie policies |
| Fig. S6 | [Two- and three-stage frontiers](supplementary/Fig_S06a_frontiers.tsv) and [all trade-off ratios](manuscript/Fig_10b_ratios.tsv) |

## Operator choices in Fig. 11 and Table S11

The two comparisons in Note S1 illustrate how an operator can identify a policy. The number of comparisons can vary. Operators may continue when multiple policies fit, when they want to check a tentative choice, or when their answers conflict. An additional answer can narrow the range, leave it unchanged or rule out every candidate.

| Feature | [Figure 11 demo](manuscript/Fig_11.html) | [Operator console](https://github.com/gunkuk/Normatively-Parameterized_Shared-Setpoint_Decision_Model/tree/codex/npsdm-operator-app/app) |
|---|---|---|
| Questions | Two published comparisons, then optional practice with synthetic groups | Introductory comparison followed by adaptive questions chosen for expected information gain |
| Inference | Each selected option must have strictly higher welfare under a shared ε. The example compares five representative rules. | Response likelihood, posterior median, credible sets and deterministic consistency checks |
| Stopping | Review after the example and select **Continue comparing** to check additional groups. Return to **Edit choices** after a conflict. | Choose a time budget or **Unlimited** for no time limit. The session can stop when information gain becomes negligible. |
| Adoption | Simulates a selection inside the current tab | Supports operator review, approval and recording in the console |

The Fig. 11 demo uses the two groups in Table S11 and the current group in Note S1. Its additional comparisons use synthetic preferences generated in [the example generator](../scripts/operator_example.py). They contribute no observations to the study. The console uses a separate 62-participant scenario bank and can choose a different second question. The posterior depends on the response model and prior. Its credible set and the strict interval in Note S1 answer different questions.

To continue beyond the worked example, select **Continue comparing** after the second response. The offline demo offers up to 128 additional synthetic groups. It selects unused comparisons that split the remaining candidates as evenly as possible. When only one rule remains, extra answers check its consistency. If all five rules are excluded, use **Edit choices** to review the comparisons. No policy is automatically adopted.

In the console, choose **Elicitation → Unlimited** for a session without a time limit. The time budget includes the time spent selecting the next question. You can check intermediate results during an active session. See the [console guide](https://github.com/gunkuk/Normatively-Parameterized_Shared-Setpoint_Decision_Model/tree/codex/npsdm-operator-app/app) for the stopping rule and Bayesian extensions.

### What the extra estimates mean

The adaptive console estimates a posterior over q = ε/(1 + ε). Its default credible set covers at least 95% of the posterior mass on the discretized grid. A set can contain several intervals. The posterior depends on the prior, the choice sensitivity and the assumed probability of a lapse. Sensitivity analyses vary those inputs. The deterministic consistency check asks whether a single ε explains the strict choices. Agreement under these two analyses is an empirical question.

The console starts with the five-person group in Fig. 11a. Each subsequent question maximizes expected information gain on the active comparison grid using previous answers. Skipping a question conveys no preference. The operator can review estimates during elicitation. Time limits, low remaining information and manual stopping can all affect the number of comparisons. The offline **Adopt policy** action changes only the state of the current browser tab.

## Fig. S6 sensitivity

Panel (b) shows two-stage tie-breaking. Comparing it with the three-stage procedure preserves frontier membership in panel (a) and 10 of the 12 ratios in panel (b). In the first interval (ε = 0 to 0.5), equity gain per unit of efficiency loss stays at 1.286. Equality gain per unit of efficiency loss falls from 5.744 to 5.623, and equality gain per unit of equity gain falls from 4.466 to 4.372.

For threshold coverage, mean efficiency changes from 0.783114 to 0.780890, mean equity stays at 0.589763, and mean equality changes from 0.914238 to 0.915981. For the Utilitarian rule, mean equality increases by approximately 0.000070. The [welfare summaries](supplementary/Fig_S05_welfare.tsv) retain full precision.

The maximum absolute change in the threshold coverage means is 0.002224 before rounding. The differences above use the unrounded values.

## Public checks

```bash
python reproduce.py
python -m unittest discover -s tests -v
python scripts/operator_example.py --choices AB
python scripts/operator_example.py --html outputs/Fig_11.html
```

The public run checks [file hashes](manifest.json), compares the Fig. 7 means and ranges across seven rules, tests tie-breaking and checks one grid example. For Fig. 7, install Matplotlib and run `python reproduce.py --render-fig7 outputs/Fig_07.svg`.

In the operator example, A represents 22 °C and B represents 23 °C. The two strict choices imply 1.73 < ε < 3.40 using rounded thresholds. Of the five representative rules, only ε = 2 lies in this interval. Try AA, BA or BB to evaluate another pair of choices.

## Authorized inputs

Participant-linked metabolic rates, screening observations and bootstrap checkpoints remain in the authorized study environment. The public observations contain reference rates for regression tests. Combining two rate vectors by participant could reveal the sex code. The study PMV estimates require the normalized rates supplied through `--rates`. The rate equation uses −161 kcal/day for female participants and +5 kcal/day for male participants. Rates are scaled to a cohort mean of 1.1 met before clipping to 0.8–2.0 met.

```bash
python reproduce.py --rates /path/to/met.csv --screening-observations /path/to/screening.csv --bootstrap-means /path/to/means.npz
python scripts/verify_supplement.py --rates /path/to/met.csv
```

- `--rates` accepts the `slot,met` export in the order of the eligible slots. The [metabolic-rate implementation](../src/npsdm/metabolic_rate.py) takes sex code, mass, BMI and age for the original eligible cohort.
- The optional screening CSV has `slot,reported_c,preference,perceived_c,measured_c` columns with 20 rows per participant. Use missing values for unavailable numeric responses. An authorized `--historical-slots` CSV with a single `slot` column can substitute for the screening observations.
- The optional bootstrap NPZ contains the `welfare` array with axes replicate × nine rules × three metrics. The original estimates.npz layout is also supported. Its mean array starts with the observed 9 × 3 matrix followed by the 1,000 replicate matrices. The program checks the first row against the recomputed observations. Verification replays replicates 0, 499 and 999, and regenerates the means and paired contrasts in Table S5 from the 1,000 saved means.

The first command recalculates Fig. 6 and Table S10, checks the eight cohort conditions and writes the bootstrap values for Fig. S4. The second command regenerates figure data, checks the tie policies, varies the coverage band and utility width, and repeats the analysis with 20 fixed-cohort draws. Keep the generated files in the authorized environment.

## Analysis conventions

- The baseline uses 2,400 fixed synthetic groups. The individual rounded mean is computed at 1 °C and the group Mean at 0.1 °C, with half-up rounding at both stages.
- The participant bootstrap samples 125 records with replacement in each of 1,000 replicates. Each replicate averages five independently seeded sets of 2,400 groups. Within-group sampling uses distinct resample positions, which can point to the same original participant. The participant seed sequence is `[20261028, replicate]`, and the group draw seed uses `bootstrap:{replicate}:{draw}`. The original-cohort metabolic rates remain fixed. Intervals use the 2.5th and 97.5th percentiles across replicates. The Maximin-minus-Utilitarian intervals for efficiency, equity and equality are [−0.03740, −0.02599], [0.10316, 0.13766] and [0.02853, 0.03968], respectively.
- Grid dominance compares efficiency, equity and equality across the 12–33 °C grid in 0.1 °C steps. A challenger may be at most 10⁻⁹ worse on every metric and must exceed the target by more than 10⁻⁹ on at least one. Off-grid rule outputs retain their evaluated welfare. The ε domain is 0–100 in 0.1 steps plus infinity. With multiple optimal temperatures at a given ε, the any/all columns indicate whether at least one or every optimum is non-dominated.
- The sensitivity analysis with stricter screening excludes 39 of 128 participants for at least one missing numeric setpoint paired with a non-neutral response. It excludes another 27 for at least two absolute perceived–measured differences above 5 °C. The study cohort excludes only the three without a numeric response. Across the 125-person cohort, 1,967 of 2,500 responses are direct and 533 are filled with concurrent perceived temperature under that condition. In the mode sensitivity, ties go to the value closest to the mean and then to the lower value.
- The baseline takes a seeded uniform draw among optima for Coverage and the Atkinson rules. The tie sensitivity for Coverage and ε = 0 first maximizes minimum utility within the original optimal set, then samples uniformly among remaining ties. The first equity-to-efficiency exchange ratio changes from 34.046 to 1.286. The archived third-stage scenario additionally maximizes equality before the final draw.
- Fig. 7 uses seven rules for both the solid series and the dashed mean within-group range. The quintiles are assigned separately within each group size. The figure describes the observed patterns by size and within-size quintile.
