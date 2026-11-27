"""Individual thermal utility on the shared temperature grid."""

import numpy as np

from . import settings


def thermal_utility(temperature, desired, width=settings.UTILITY_WIDTH_C):
    return np.clip(1 - np.abs(np.asarray(temperature) - desired) / width, settings.UTILITY_FLOOR, 1)
