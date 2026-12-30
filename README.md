# Selecting a shared setpoint in multi-occupant thermal environments: An Atkinson-based framework for adjustable welfare priorities

How should a group choose one indoor temperature when occupants prefer different setpoints? This study compares nine decision rules across 2,400 groups drawn from 125 participants. The Atkinson parameter ε adjusts the weight given to occupants with low thermal utility.

[Manuscript figures](results/manuscript/) · [Supplementary figures and tables](results/supplementary/) · [Reproduction guide](results/README.md)

## Try Fig. 11

[Download the interactive example](https://github.com/gunkuk/Normatively-Parameterized_Shared-Setpoint_Decision_Model/raw/refs/heads/main/results/manuscript/Fig_11.html) · [View the manuscript figure](results/manuscript/Fig.11.png) · [Run the operator console](https://github.com/gunkuk/Normatively-Parameterized_Shared-Setpoint_Decision_Model/tree/codex/npsdm-operator-app/app#run-locally)

Open the downloaded HTML file in a browser. Choose **A** for the first group and **B** for the second to reproduce Table S11. The only compatible rule among the five candidates is ε = 2. It recommends **23.6 °C** for the current group.

The two choices illustrate the calculation. **You can continue comparing groups after the second choice.** Additional responses can narrow the range of policies or reveal inconsistent choices. The [operator console](https://github.com/gunkuk/Normatively-Parameterized_Shared-Setpoint_Decision_Model/tree/codex/npsdm-operator-app/app) supports longer adaptive sessions and Bayesian uncertainty estimates.

For a longer survey, connect to the console, open **Elicitation** and select **Unlimited** to remove the time limit. After the introductory comparison, the console chooses questions using the responses so far. The console reports a posterior median and credible set. The [guide](results/README.md#operator-choices-in-fig-11-and-table-s11) explains how to interpret these estimates alongside the worked example.

## Run the analysis

Use Python 3.11 in a virtual environment and run these commands from the repository root.

```bash
python -m pip install -r requirements.txt
python reproduce.py
```

The public checks verify the result files, regenerate the Fig. 7 series and check the tie-breaking analysis.

## Data access

The [public inputs](data/inputs/) support group sampling and the utility calculations. Recomputing the PMV comparator and participant-level bootstrap requires [authorized inputs](results/README.md#authorized-inputs). The [model](src/npsdm/) and [analysis code](src/analysis/) implement the decision rules and sensitivity analyses.

[MIT license for code](LICENSE) · [CC BY 4.0 for data](LICENSE-DATA)
