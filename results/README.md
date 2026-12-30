# Reproducing the figures and tables

Each TSV file contains a header row and tab-separated values. Use the figure or table number to locate the reported result. Commands below run from the repository root. Files generated with study inputs go to `outputs/authorized/`.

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
| Fig. 11 | [Worked example](../scripts/operator_example.py) with the choices in Note S1 and Table S11 |

## Supplementary material

| Item | Calculation or file |
|---|---|
| Table S1 | [PMV settings](../src/npsdm/settings.py) and [metabolic rates](../src/npsdm/metabolic_rate.py) |
| Tables S2–S3 | [Coverage thresholds and group seeds](../src/analysis/supplement.py) produce `S2.csv` and `S3.csv`. |
| Table S4 and Fig. S3 | [Seed variability](supplementary/Table_S04_seed_variability.tsv) and [Seed differences](supplementary/Fig_S03_seed_differences.tsv) across 20 draws |
| Table S5 and Fig. S4 | [Welfare](supplementary/Table_S05a_welfare.tsv) · [Differences](supplementary/Table_S05b_differences.tsv) · [Participant bootstrap](supplementary/bootstrap/) |
| Tables S6 and S9 | [Tie ranges](supplementary/Tables_S06_S09_ties.tsv) with the overall, odd and even panels |
| Table S7 | [Tie breaking](supplementary/Table_S07_tie_breaking.tsv) after each successive criterion |
| Table S8 | [Width ranks](supplementary/Table_S08_width_ranks.tsv) for 4, 6 and 8 °C |
| Table S10 | [Table S10 pareto](supplementary/Table_S10_pareto.tsv) across nine rules and 211 candidates · [Grid analysis](supplementary/pareto/) |
| Table S11 and Note S1 | [Operator choices](../scripts/operator_example.py) with indifference points near 3.40 and 1.73 |
| Figs. S1–S2 | [Response sensitivity](supplementary/response_sensitivity/) and [numerical-only analysis](../src/analysis/supplement.py) |
| Fig. S5 | [Welfare](supplementary/Fig_S05_welfare.tsv) for three tie policies |
| Fig. S6 | [Two-stage tie-breaking](../src/analysis/supplement.py) generates `figS6a.csv` with threshold coverage. Select `max_min_then_random` in [Fig. S6b ratios](manuscript/Fig_10b_ratios.tsv). |

## Public checks

```bash
python reproduce.py
python -m unittest discover -s tests -v
python scripts/operator_example.py --choices AB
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
