# R2 analysis and data access

Use the [manuscript index](../README.md#find-a-result) for final numbering. Archive filenames retain their original analysis numbers. The tie panels correspond to S6 and S9, the successive criteria to S7, and the width ranks to S8. The seed summaries and differences correspond to S4 and Fig. S3. A1 and A2 supply Table S5. B1 supplies Table S10.

## Decision model

Each occupant has utility max(0.001, 1 − |T − d| / W) at setpoint T for desired temperature d and width W = 6 °C. The Atkinson score is the power mean of utilities with exponent 1 − ε. At ε = 1 it is the geometric mean. At infinity it is the minimum. The nine rules include PMV, threshold coverage, mean, median and five Atkinson levels (0, 0.5, 1, 2 and infinity). See the [rule evaluator](../model/npsdm/interpreter.py) and [welfare calculations](../model/npsdm/social.py).

## PMV inputs

The corrected PMV calculation uses female code 0 with −161 kcal/day and male code 1 with +5 kcal/day in the resting energy expenditure equation. Rates are normalized to 1.1 met over the 125 eligible participants before clipping to 0.8–2.0 met. The PMV calculation retains its environment, clothing and air speed inputs. The correction changed 2,101 of the 2,400 PMV setpoints. The other eight rules produced identical decisions and welfare. PMV remained non-dominated in 94 groups among the nine rules and in 75 when compared with all 211 temperature candidates. [Mifflin et al., equations 7–8](https://doi.org/10.1093/ajcn/51.2.241)

| Directory | Contents |
|---|---|
| [pmv/](pmv/) | Corrected Fig. 6, 8 and 9 data, utility-width ranks, and the 20 fixed-cohort group redraws |
| [bootstrap/](bootstrap/) | A0–A7 for 1,000 participant resamples |
| [pareto/](pareto/) | B1–B6 for grid non-dominance, frontier properties and ε compatibility |
| [cohort/](cohort/) | Eight conditions crossing cohort, missing-response handling and representative setpoint |
| [ties/](ties/) | Tie frequencies, supplementary tables and changes in welfare and exchange ratios |
| [fig7/](fig7/) | Updated [editable SVG](fig7/Fig.7.svg) and its [plot data](fig7/figure_data.tsv) |

## Analysis conventions

- The baseline uses 2,400 fixed synthetic groups. The individual rounded mean is computed at 1 °C and the group Mean at 0.1 °C, with half-up rounding at both stages.
- The participant bootstrap samples 125 records with replacement in each of 1,000 replicates. Each replicate averages five independently seeded sets of 2,400 groups. Within-group sampling uses distinct resample positions, which can point to the same original participant. The participant seed sequence is `[20261028, replicate]`, and the group draw seed uses `bootstrap:{replicate}:{draw}`. The original-cohort metabolic rates remain fixed. Intervals use the 2.5th and 97.5th percentiles across replicates. The Maximin-minus-Utilitarian intervals for efficiency, equity and equality are [−0.03740, −0.02599], [0.10316, 0.13766] and [0.02853, 0.03968], respectively.
- Grid dominance compares efficiency, equity and equality across the 12–33 °C grid in 0.1 °C steps. A challenger may be at most 10⁻⁹ worse on every metric and must exceed the target by more than 10⁻⁹ on at least one. Off-grid rule outputs retain their evaluated welfare. The ε domain is 0–100 in 0.1 steps plus infinity. With multiple optimal temperatures at a given ε, the any/all columns indicate whether at least one or every optimum is non-dominated.
- Historical screening excludes 39 of 128 participants for at least one missing numeric setpoint paired with a non-neutral response. It excludes another 27 for at least two absolute perceived–measured differences above 5 °C. The revised cohort excludes only the three without a numeric response. Across the 125-person cohort, 1,967 of 2,500 responses are direct and 533 are filled with concurrent perceived temperature under that condition. In the mode sensitivity, ties go to the value closest to the mean and then to the lower value.
- The baseline takes a seeded uniform draw among optima for Coverage and the Atkinson rules. The tie sensitivity for Coverage and ε = 0 first maximizes minimum utility within the original optimal set, then samples uniformly among remaining ties. The first equity-to-efficiency exchange ratio changes from 34.046 to 1.286. The archived third-stage scenario additionally maximizes equality before the final draw.
- Fig. 7 uses seven rules for both the solid series and the dashed mean within-group range. The quintiles are assigned separately within each group size. The figure describes the observed patterns by size and within-size quintile.

## Verification and regeneration

```bash
python reproduce_r2.py
python -m pip install matplotlib
python reproduce_r2.py --render-fig7 outputs/Fig.7.svg
```

Matplotlib is needed only for rendering, and the source SVG uses Times New Roman. Public verification covers the archive hashes, the baseline and maximum-minimum trade-offs, a direct grid comparison, and all Fig. 7 values recalculated from the simulated groups.

### Authorized inputs

The R1 repository already exposes its historical metabolic rates. Joining those rates to the corrected rates by slot reveals the sex code from the direction of the change. The R2 public archive publishes summary evidence. Participant-linked inputs, corrected group-level decision files and replicate-level checkpoint arrays stay in the authorized study environment.

```bash
python reproduce_r2.py --rates /path/to/r2-met.csv \
  --screening-observations /path/to/screening.csv \
  --bootstrap-means /path/to/replicate_means.npz
```

- `--rates` accepts the corrected `slot,met` export in the order of the eligible slots. The [metabolic-rate implementation](../model/npsdm/metabolic_rate.py) takes sex code, mass, BMI and age for the original eligible cohort.
- The optional screening CSV has `slot,reported_c,preference,perceived_c,measured_c` columns with 20 rows per participant. Use missing values for unavailable numeric responses. An authorized `--historical-slots` CSV with a single `slot` column can substitute for the screening observations.
- The optional bootstrap NPZ contains the `welfare` array with axes replicate × nine rules × three metrics. The original estimates.npz layout is also supported. Its mean array starts with the observed 9 × 3 matrix followed by the 1,000 replicate matrices. The program checks the first row against the recomputed observations. Verification replays replicates 0, 499 and 999, and regenerates the A1 mean rows and all A2 summaries from the 1,000 saved means.

The authorized step reruns the corrected primary welfare results and B1–B6. Add the screening input to re-evaluate the eight cohort conditions. Detailed run outputs are written under the Git-ignored `outputs/r2-private/` directory.

### Supplementary calculations

```bash
python verify_supplement.py --rates /path/to/r2-met.csv
```

This run uses the corrected rates to regenerate the 2,400 groups, compute the numerical-only sensitivity, test three coverage bands and three utility widths, and repeat the fixed-cohort analysis for seeds 1–20. It checks the numerical data behind Figs. 6, 8 and 9, the tie policies, and the published seed and width summaries. The original Pareto file covers seven rules. The regenerated Fig. S6a adds threshold coverage under two-stage tie-breaking and recomputes all three pairwise frontiers. The other rules use their primary decisions.

Local CSV outputs under `outputs/r2-private/` include Figs. 4–5, the group and quintile summaries for Fig. 7, Fig. 10, Figs. S1–S2 and S6a, and Tables S2–S3. The bootstrap option above supplies Fig. S4 distributions. Keep participant-linked outputs in the study environment. Public files include summary tables for 1,000 replicates. A full replay of the resampling design requires 5,000 group draws of 2,400 groups each. The verification command samples three of the 1,000 replicates for replay.

The original R1 input file is the source of the ordered response slots. Corrected participant-level rates and screening observations are restricted. The PMV code and aggregate evidence are public. Reuse terms are in [LICENSE-DATA](../LICENSE-DATA).
