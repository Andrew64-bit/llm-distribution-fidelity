"""Comparison of six-face outcome distributions in two languages.

The test conditions on the face totals and the sizes of both groups.
The language labels must be exchangeable under the null hypothesis.
Multiple model comparisons may be adjusted with holm().
"""
from math import comb

__test__ = False  # Analysis module; avoid automatic pytest collection.


def compare_languages(a, b):
    """Return (observed TV, exact p) for two sequences of six counts.

    TV = half the sum of absolute differences between relative frequencies.
    The p-value includes assignments at equal distance from the null.
    Group sizes may differ, provided both are positive.
    """
    a, b = tuple(a), tuple(b)
    if len(a) != 6 or len(b) != 6 or any(type(x) is not int or x < 0 for x in a + b):
        raise ValueError("Each language requires six nonnegative integer counts.")
    n, m = sum(a), sum(b)
    if not n or not m:
        raise ValueError("Each language requires at least one valid roll.")
    if n > m:
        a, b, n, m = b, a, m, n

    # The sum of positive deviations equals half the sum of
    # absolute deviations. The n*m factor avoids rounding in the test.
    threshold = sum(max(0, m * x - n * y) for x, y in zip(a, b))
    if threshold == 0:
        return 0.0, 1.0
    total = n + m
    remaining = total
    favourable = 0
    states = {(0, 0): 1}  # (assigned rolls in the first language, deviation) -> weight
    for t in sorted(x + y for x, y in zip(a, b) if x + y):
        remaining -= t
        # Among t rolls of this face, x receive the first language.
        weights = [comb(t, x) for x in range(min(n, t) + 1)]
        deviations = [max(0, total * x - n * t) for x in range(len(weights))]
        completions = [comb(remaining, r) for r in range(min(n, remaining) + 1)]
        new_states = {}
        for (assigned, deviation), weight in states.items():
            available = n - assigned
            for x in range(max(0, available - remaining), min(t, available) + 1):
                r = available - x
                s = deviation + deviations[x]
                # The extra deviation is at most m*r. If even the minimum
                # reaches the threshold, count all extensions together.
                if s + m * r < threshold:
                    continue
                w = weight * weights[x]
                if s + max(0, total * r - n * remaining) >= threshold:
                    favourable += w * completions[r]
                else:
                    key = (assigned + x, s)
                    new_states[key] = new_states.get(key, 0) + w
        states = new_states
    return threshold / (n * m), favourable / comb(total, n)


def holm(ps):
    """Adjust p-values by the Holm method, preserving input order."""
    ps = [float(p) for p in ps]
    if any(not 0 <= p <= 1 for p in ps):
        raise ValueError("Each p-value must be in [0, 1].")
    k = len(ps)
    adjusted = [0.0] * k
    maximum = 0.0
    for j, i in enumerate(sorted(range(k), key=ps.__getitem__)):
        maximum = max(maximum, min(1.0, (k - j) * ps[i]))
        adjusted[i] = maximum
    return adjusted
