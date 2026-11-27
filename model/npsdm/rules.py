"""Conventional and Atkinson shared-setpoint decision rules."""

from __future__ import annotations

from hashlib import sha256
import math

import numpy as np

from . import settings


TOL = 1e-9
GRID = np.round(
    settings.SETPOINT_MIN_C
    + np.arange(
        int(round((settings.SETPOINT_MAX_C - settings.SETPOINT_MIN_C) / settings.SETPOINT_STEP_C))
        + 1
    )
    * settings.SETPOINT_STEP_C,
    10,
)


def _pmv_fanger(ta: float, tr: float, vel: float, rh: float, met: float, clo: float) -> float:
    """Calculate PMV using the ISO 7730 heat-balance iteration."""
    pa = rh * 10.0 * math.exp(16.6536 - 4030.183 / (ta + 235.0))
    icl = 0.155 * clo
    m = met * 58.15
    mw = m
    fcl = 1.05 + 0.645 * icl if icl > 0.078 else 1.0 + 1.29 * icl
    hcf = 12.1 * math.sqrt(vel)
    taa = ta + 273.0
    tra = tr + 273.0
    tcla = taa + (35.5 - ta) / (3.5 * icl + 0.1)
    p1 = icl * fcl
    p2 = p1 * 3.96
    p3 = p1 * 100.0
    p4 = p1 * taa
    p5 = 308.7 - 0.028 * mw + p2 * (tra / 100.0) ** 4
    xn = tcla / 100.0
    hc = hcf
    for _ in range(150):
        previous = xn
        hcn = 2.38 * abs(100.0 * previous - taa) ** 0.25
        hc = max(hcf, hcn)
        xn = (p5 + p4 * hc - p2 * previous**4) / (100.0 + p3 * hc)
        if abs(xn - previous) <= 1e-5:
            break
    tcl = 100.0 * xn - 273.0
    hl1 = 3.05e-3 * (5733.0 - 6.99 * mw - pa)
    hl2 = 0.42 * (mw - 58.15) if mw > 58.15 else 0.0
    hl3 = 1.7e-5 * m * (5867.0 - pa)
    hl4 = 0.0014 * m * (34.0 - ta)
    hl5 = 3.96 * fcl * (xn**4 - (tra / 100.0) ** 4)
    hl6 = fcl * hc * (tcl - ta)
    thermal_load = mw - hl1 - hl2 - hl3 - hl4 - hl5 - hl6
    return (0.303 * math.exp(-0.036 * m) + 0.028) * thermal_load


def tie_choice(desired, indices):
    if len(indices) == 1:
        return indices[0]
    # Preserve participant draw order and use a platform-independent byte encoding.
    payload = desired.astype("<f8").tobytes() + indices.astype("<i8").tobytes()
    seed = int.from_bytes(sha256(payload).digest()[:8], "little")
    return np.random.default_rng(seed).choice(indices)
