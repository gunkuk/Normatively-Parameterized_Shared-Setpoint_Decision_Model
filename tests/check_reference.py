#!/usr/bin/env python
"""Run regression checks against the fixed input fixtures."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from npsdm import submission


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-input", action="store_true", help="Check input and artwork checksums and group membership")
    mode.add_argument("--smoke", action="store_true", help="Reproduce six of the reference groups")
    mode.add_argument("--full", action="store_true", help="Verify all 2,400 reference groups")
    args = parser.parse_args()
    report = submission.verify_inputs() if args.verify_input else submission.run(smoke=args.smoke)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
