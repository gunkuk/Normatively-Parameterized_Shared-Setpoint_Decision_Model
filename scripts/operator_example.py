"""Reproduce Fig. 11 and Note S1 using the study welfare functions."""
import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from npsdm.rules import GRID, TOL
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


def run(choices="AB"):
    lower, upper = 0., np.inf
    consistent = set(LEVELS)
    roots = []
    for desired, choice in zip(QUESTIONS, choices):
        options = np.array([[22.], [23.]])
        utilities = thermal_utility(options, desired)
        root = threshold(utilities)
        roots.append(root)
        print("Desired temperatures", desired)
        for label, deviations in zip("AB", abs(options - desired)):
            print(label, "mean and maximum deviations", deviations.mean(), deviations.max())
        print("Indifference at", round(root, 8), "choice", choice)
        if choice == "A":
            upper = min(upper, root)
        else:
            lower = max(lower, root)
        for level in LEVELS:
            a, b = welfare(utilities, level)
            if (a <= b if choice == "A" else b <= a):
                consistent.discard(level)
    print("Strict lower and upper bounds", lower, upper) if lower < upper else print("Incompatible choices")
    print("Consistent representative rules", sorted(consistent))
    scores = thermal_utility(GRID[:, None], CURRENT)
    print("Current group", CURRENT)
    for level in sorted(consistent | {0}):
        objective = welfare(scores, level)
        for i in np.flatnonzero(objective >= objective.max() - TOL):
            deviations = abs(GRID[i] - np.array(CURRENT))
            print("epsilon", level, "temperature", GRID[i], "metrics", metrics(scores[i]).round(3),
                  "deviations", deviations.mean().round(2), deviations.max().round(2))
    return roots, consistent


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--choices", choices=["AA", "AB", "BA", "BB"], default="AB")
    run(parser.parse_args().choices)
