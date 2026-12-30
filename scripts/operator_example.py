"""Reproduce Fig. 11 and Note S1 using the study welfare functions."""
import argparse
import json
from itertools import combinations_with_replacement
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from npsdm.rules import GRID, TOL, tie_choice
from npsdm.social import welfare, metrics
from npsdm.utility import thermal_utility

QUESTIONS = ([22, 22, 22, 23, 24], [22, 22, 22, 22, 26])
LEVELS = (0, .5, 1, 2, np.inf)
CURRENT = [20, 24, 25, 25, 25]


def threshold(utilities):
    """Bisect the unique crossing for each of the two published examples."""
    low, high = 0., 4.
    for _ in range(48):
        mid = (low + high) / 2
        a, b = welfare(utilities, mid)
        if a > b:
            low = mid
        else:
            high = mid
    return (low + high) / 2


NAMES = ("Utilitarian", "Low inequality-aversion", "Nash social welfare",
         "High inequality-aversion", "Maximin")


def outcome(group, temperature):
    """Return unrounded Fig. 11 quantities for a single group and option."""
    deviation = abs(temperature - np.asarray(group))
    values = metrics(thermal_utility(temperature, group))
    return dict(temperature=float(temperature), average=float(deviation.mean()),
                maximum=float(deviation.max()), scores=values.tolist())


def comparison(desired):
    options = [outcome(desired, t) for t in (22., 23.)]
    utilities = thermal_utility(np.array([[22.], [23.]]), desired)
    # Thresholds are specific to the two worked questions. Extension questions
    # filter the five policies directly, without assuming a unique crossing.
    preferred = {"A": [], "B": []}
    for i, level in enumerate(LEVELS):
        a, b = welfare(utilities, level)
        if a > b + TOL:
            preferred["A"].append(i)
        if b > a + TOL:
            preferred["B"].append(i)
    return dict(desired=list(desired), options=options, preferred=preferred)


def practice_questions():
    """Synthetic five-person comparisons, separate from the participant data."""
    # For this family A reduces mean deviation and B reduces maximum deviation.
    pool = []
    for group in combinations_with_replacement(range(20, 28), 5):
        if max(group) - 22 <= 23 - min(group):
            continue
        if sum(abs(x - 22) for x in group) >= sum(abs(x - 23) for x in group):
            continue
        if list(group) in QUESTIONS:
            continue
        q = comparison(group)
        a, b = q["preferred"]["A"], q["preferred"]["B"]
        if a and b and len(a) + len(b) == len(LEVELS):
            pool.append(q)
    return pool


def example(choices="AB"):
    if choices not in ("AA", "AB", "BA", "BB"):
        raise ValueError("Choose A or B for each of the two questions")
    compatible = set(range(len(LEVELS)))
    questions = []
    for desired, choice in zip(QUESTIONS, choices, strict=True):
        utilities = thermal_utility(np.array([[22.], [23.]]), desired)
        root = threshold(utilities)
        question = comparison(desired)
        questions.append(dict(**question, root=root))
        compatible.intersection_update(question["preferred"][choice])

    utilities = thermal_utility(GRID[:, None], CURRENT)
    policies = []
    for level, name in zip(LEVELS, NAMES, strict=True):
        objective = welfare(utilities, level)
        candidates = np.flatnonzero(objective >= objective.max() - TOL)
        i = tie_choice(np.asarray(CURRENT), candidates)
        policies.append(dict(name=name, epsilon=str(level) if np.isfinite(level) else "∞",
                             **outcome(CURRENT, GRID[i])))
    return dict(questions=questions, current=CURRENT, policies=policies,
                compatible=sorted(compatible))


def run(choices="AB"):
    data = example(choices)
    roots = [q["root"] for q in data["questions"]]
    for q, choice in zip(data["questions"], choices):
        print("Preferred temperatures", q["desired"])
        for label, opt in zip("AB", q["options"]):
            print(label, f"{opt['temperature']:.1f}", "average and maximum deviations",
                  f"{opt['average']:.2f}", f"{opt['maximum']:.2f}", "welfare scores",
                  np.round(opt["scores"], 3))
        print("Indifference at", round(q["root"], 8), "choice", choice)
    lower = max([0.] + [r for r, c in zip(roots, choices) if c == "B"])
    upper = min([np.inf] + [r for r, c in zip(roots, choices) if c == "A"])
    if lower < upper:
        print("Strict lower and upper bounds" if "B" in choices else "Inclusive zero and strict upper bound",
              lower, upper)
    else:
        print("Incompatible choices")
    consistent = {LEVELS[i] for i in data["compatible"]}
    print("Consistent representative rules", sorted(consistent))
    print("Current group", CURRENT)
    for i, row in enumerate(data["policies"]):
        marker = "*" if i in data["compatible"] else " "
        print(marker, row["name"], "epsilon", row["epsilon"], "temperature", row["temperature"],
              "metrics", np.round(row["scores"], 3), "deviations",
              f"{row['average']:.2f}", f"{row['maximum']:.2f}")
    return roots, consistent


def render_demo():
    """Embed the two worked questions and the optional practice bank."""
    data = example()
    data.pop("compatible")
    data["practice"] = practice_questions()
    template = Path(__file__).with_name("fig11.html").read_text(encoding="utf-8")
    # Keep full precision for policy filtering and round only for the browser.
    def display_value(value):
        if isinstance(value, float):
            return round(value, 10)
        if isinstance(value, list):
            return [display_value(v) for v in value]
        if isinstance(value, dict):
            return {key: display_value(v) for key, v in value.items()}
        return value

    payload = json.dumps(display_value(data), ensure_ascii=False, allow_nan=False,
                         separators=(",", ":"))
    template = template.replace("__COUNT__", str(len(data["practice"])))
    return template.replace("__STUDY_DATA__", payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--choices", choices=["AA", "AB", "BA", "BB"], default="AB")
    parser.add_argument("--html", type=Path, help="Write the standalone interactive Fig. 11")
    options = parser.parse_args()
    run(options.choices)
    if options.html:
        options.html.parent.mkdir(exist_ok=True, parents=True)
        options.html.write_text(render_demo(), encoding="utf-8", newline="\n")
