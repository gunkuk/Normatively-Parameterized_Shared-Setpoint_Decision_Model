"""Inputs for the 125-participant revised manuscript."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .desired_setpoint import rounded_mean

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data/submission"


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def load_inputs():
    reference = json.loads((SOURCE / "reference.json").read_text(encoding="utf-8"))
    for name, expected in reference["input_sha256"].items():
        if checksum(SOURCE / name) != expected:
            raise ValueError(f"Input checksum changed: {name}")
    observations = pd.read_csv(SOURCE / "observations.csv", keep_default_na=False, dtype={"tp_zero": str})
    if len(observations) != 128 or observations.slot.tolist() != list(range(1, 129)):
        raise ValueError("Expected 128 ordered participant slots")
    records = []
    for row in observations.itertuples():
        reported = row.reported_c.split(";")
        filled = row.filled_c.split(";")
        neutral = row.tp_zero
        if len(reported) != 20 or len(filled) != 20 or len(neutral) != 20 or set(neutral) - {"0", "1"}:
            raise ValueError(f"Invalid observation count or response mask at slot {row.slot}")
        if all(value == "NA" for value in reported):
            continue
        values = np.array(filled, dtype=float)
        if not np.isfinite(values).all() or any(
            raw != "NA" and float(raw) != actual for raw, actual in zip(reported, values)
        ):
            raise ValueError(f"Invalid filled observations at slot {row.slot}")
        no_change = values[np.array(list(neutral)) == "1"]
        records.append(dict(
            subject=row.slot, met=float(row.met), representative_c=rounded_mean(filled, "1"),
            within_sd=values.std(ddof=1), within_iqr=np.ptp(np.quantile(values, [.25, .75])),
            tp_zero_mean=no_change.mean() if len(no_change) else np.nan,
        ))
    people = pd.DataFrame(records)
    if len(people) != 125 or not people.met.between(.8, 2).all():
        raise ValueError("Expected 125 eligible participants with valid metabolic rates")
    return people, reference
