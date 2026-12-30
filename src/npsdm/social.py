"""Atkinson welfare and group evaluation metrics."""

import numpy as np


def welfare(utilities, epsilon):
    if epsilon == 0:
        return utilities.mean(axis=-1)
    if epsilon == 1:
        return np.exp(np.log(utilities).mean(axis=-1))
    if np.isinf(epsilon):
        return utilities.min(axis=-1)
    power = 1 - epsilon
    return np.mean(utilities ** power, axis=-1) ** (1 / power)


def metrics(utilities):
    ordered = np.sort(utilities, axis=-1)
    count = ordered.shape[-1]
    gini = 2 * np.sum(ordered * np.arange(1, count + 1), axis=-1)
    gini /= count * ordered.sum(axis=-1)
    gini -= (count + 1) / count
    return np.stack([utilities.mean(axis=-1), ordered[..., 0], 1 - gini], axis=-1)
