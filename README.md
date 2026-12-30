# Selecting a shared setpoint in multi-occupant thermal environments: An Atkinson-based framework for adjustable welfare priorities

How should a group choose one indoor temperature when occupants prefer different setpoints? This study compares nine decision rules across 2,400 groups drawn from 125 participants. The Atkinson parameter ε adjusts the weight given to occupants with low thermal utility.

[Manuscript figures](results/manuscript/) · [Supplementary figures and tables](results/supplementary/) · [Reproduction guide](results/README.md)

## Run the analysis

Use Python 3.11 in a virtual environment and run these commands from the repository root.

```bash
python -m pip install -r requirements.txt
python reproduce.py
```

The public checks verify the result files, regenerate the Fig. 7 series and check the tie-breaking analysis. The worked example in Fig. 11 and Table S11 selects ε = 2 and a shared setpoint of 23.6 °C. Run `python scripts/operator_example.py --choices AB` to inspect the two choices.

## Data access

The [public inputs](data/inputs/) support group sampling and the utility calculations. Recomputing the PMV comparator and participant-level bootstrap requires [authorized inputs](results/README.md#authorized-inputs). The [model](src/npsdm/) and [analysis code](src/analysis/) implement the decision rules and sensitivity analyses.

[MIT license for code](LICENSE) · [CC BY 4.0 for data](LICENSE-DATA)
