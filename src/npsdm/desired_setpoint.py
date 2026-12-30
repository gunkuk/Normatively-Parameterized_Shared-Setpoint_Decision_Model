"""Rounded means for individual and group setpoints."""

from decimal import Decimal, ROUND_HALF_UP


def rounded_mean(values, quantum):
    mean = sum(Decimal(str(value)) for value in values) / len(values)
    return float(mean.quantize(Decimal(quantum), rounding=ROUND_HALF_UP))
