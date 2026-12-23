"""Exact Pearson test for six faces, each with probability 1/6."""

def minimum_triplet(m):
    a, r = divmod(m, 3)
    return 3 * a * a + r * (2 * a + 1)


def triplet_counts(m, binom):
    """Count length-m strings over three symbols by the sum of squared counts."""
    weights = {}
    for a in range(m // 3 + 1):
        x = binom[m][a]
        r = m - a
        row = binom[r]
        for b in range(a, r // 2 + 1):
            c = r - b
            k = a*a + b*b + c*c
            perm = 1 if a == c else 3 if a == b or b == c else 6
            weights[k] = weights.get(k, 0) + perm * x * row[b]
    return sorted(weights.items())


def pearson_tail(n, threshold):
    """Number of sequences with chi-square at least as large as observed.

    For fixed n, chi-square increases with the sum of squared counts.
    Split the faces into two triplets and sum over all possible lengths
    of their subsequences. Positions of the first triplet can be
    chosen in comb(n,m) ways. All combinatorial calculations are integer-valued.
    """
    binom = [[1]]
    for i in range(1, n + 1):
        row = binom[-1]
        binom.append([1] + [row[j - 1] + row[j] for j in range(1, i)] + [1])
    total = 0
    for m in range(n // 2 + 1):
        r = n - m
        if m*m + r*r < threshold:
            continue
        if minimum_triplet(m) + minimum_triplet(r) >= threshold:
            favourable = 3**n
        else:
            sx = triplet_counts(m, binom)
            dx = sx if m == r else triplet_counts(r, binom)
            j = len(dx)
            running_sum = favourable = 0
            for q, weight in sx:
                while j and q + dx[j - 1][0] >= threshold:
                    j -= 1
                    running_sum += dx[j][1]
                favourable += running_sum * weight
        total += (1 if m == r else 2) * binom[n][m] * favourable
    return total
