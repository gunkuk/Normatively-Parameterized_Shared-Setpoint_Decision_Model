#!/usr/bin/env python
"""Run the stand-alone BAE R1 reproduction."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "model"))

from npsdm import submission


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-input", action="store_true", help="Check input and artwork checksums and group membership")
    mode.add_argument("--smoke", action="store_true", help="Reproduce six of the manuscript's groups")
    mode.add_argument("--full", action="store_true", help="Reproduce all 2,400 groups and supplementary analyses")
    args = parser.parse_args()
    report = submission.verify_inputs() if args.verify_input else submission.run(smoke=args.smoke)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
