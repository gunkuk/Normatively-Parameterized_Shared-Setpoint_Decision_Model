"""Deterministic synthetic-group sampling for the revised manuscript."""
from hashlib import sha256

import numpy as np

from . import settings


def group_seed(size, seed=None):
    key = f"{size}|pooled|annual|0" if seed is None else f"{size}|revision|{seed}"
    return int(sha256(key.encode()).hexdigest()[:8], 16)


def draw_groups(participant_count, smoke=False, seed=None):
    sizes = settings.SMOKE_GROUP_SIZES if smoke else settings.GROUP_SIZES
    repetitions = settings.SMOKE_REPETITIONS if smoke else settings.REPETITIONS
    members = []
    for size in sizes:
        rng = np.random.default_rng(group_seed(size, seed))
        members.extend(rng.choice(participant_count, size, replace=False) for _ in range(repetitions))
    return members, np.repeat(sizes, repetitions), np.tile(np.arange(repetitions), len(sizes))


def heterogeneity_quintiles(sizes, repetitions, heterogeneity):
    quintiles = np.empty(len(sizes), dtype=int)
    for size in np.unique(sizes):
        rows = np.flatnonzero(sizes == size)
        order = rows[np.lexsort((repetitions[rows], heterogeneity[rows]))]
        quintiles[order] = 1 + 5 * np.arange(len(rows)) // len(rows)
    return quintiles
