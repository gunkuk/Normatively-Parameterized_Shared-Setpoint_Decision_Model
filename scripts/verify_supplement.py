"""Recalculate figure data and supplementary sensitivity analyses."""
import argparse
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reproduce import submission, draw_groups, evaluate, load_rates, table
from analysis.supplement import verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rates", required=True, type=Path)
    args = parser.parse_args()
    people, _, _ = submission.load_inputs()
    revised = load_rates(people, args.rates)
    groups, sizes, repetitions = draw_groups(len(revised))
    verify(revised, groups, sizes, repetitions, evaluate(revised, groups), table)


if __name__ == "__main__":
    main()
