# NPSDM reproducibility package

Reproduction package for *Selecting a shared setpoint in multi-occupant thermal environments: An Atkinson-based framework for adjustable welfare priorities*.

- [R2 revision evidence](revision/README.md) provides the corrected PMV analysis, participant bootstrap, full-grid Pareto analysis, cohort and tie-policy sensitivities, and the updated Fig. 7.
- The R1 reproduction below recreates the submission of 25 November 2026.

```bash
python -m pip install -r requirements.txt
python reproduce_r2.py
```

The public R2 verification checks the archive, regenerates the seven-rule Fig. 7 data and tie-policy trade-offs, and cross-checks a full-grid Pareto example. The [R2 input contract](revision/README.md#authorized-inputs) describes the inputs needed for the complete participant-dependent checks.

## R1 reproduction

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

## Licenses

The code uses the [MIT License](LICENSE). The study data are provided, to the extent of the licensors' rights, under [CC BY 4.0](LICENSE-DATA).
