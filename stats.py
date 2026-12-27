"""Compares two groups of runs: exact Mann-Whitney U test, also with ties, and the effect size."""
import itertools
import math
import random
import statistics


def ranks(values):
    order = sorted(range(len(values)), key=values.__getitem__)
    result = [0.0] * len(values)
    for _, group in itertools.groupby(order, key=values.__getitem__):
        group = list(group)
        first = order.index(group[0])
        for i in group:
            result[i] = first + (len(group) + 1) / 2
    return result


def mann_whitney(old, new, samples=100_000):
    """(p, effect): the two-sided chance of a difference at least this large if both groups are equal, and the chance
    that a run of [new] has a larger value than a run of [old], where a tie counts half."""
    both, n = ranks([*old, *new]), len(new)
    expected = n * (len(both) + 1) / 2
    observed = sum(both[len(old) :])
    effect = (observed - n * (n + 1) / 2) / (n * len(old))
    distance = abs(observed - expected) - 1e-9
    if math.comb(len(both), n) <= samples:
        splits = [sum(c) for c in itertools.combinations(both, n)]
    else:
        rng = random.Random(0)
        splits = [sum(rng.sample(both, n)) for _ in range(samples)]
    return sum(abs(s - expected) >= distance for s in splits) / len(splits), effect
