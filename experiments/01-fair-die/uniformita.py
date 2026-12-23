"""Test esatto di Pearson per sei facce con probabilità 1/6."""

def minimo_tris(m):
    a, r = divmod(m, 3)
    return 3 * a * a + r * (2 * a + 1)


def tris(m, binom):
    """Conta parole di lunghezza m su 3 simboli per somma dei quadrati."""
    pesi = {}
    for a in range(m // 3 + 1):
        x = binom[m][a]
        r = m - a
        row = binom[r]
        for b in range(a, r // 2 + 1):
            c = r - b
            k = a*a + b*b + c*c
            perm = 1 if a == c else 3 if a == b or b == c else 6
            pesi[k] = pesi.get(k, 0) + perm * x * row[b]
    return sorted(pesi.items())


def coda_pearson(n, soglia):
    """Numero di sequenze con chi quadro almeno pari a quello osservato.

    Per n fissato il chi quadro cresce con la somma dei quadrati dei conteggi.
    Dividiamo le facce in due terne e sommiamo su tutte le possibili lunghezze
    delle rispettive sottosequenze. Le posizioni della prima terna possono
    essere scelte in comb(n,m) modi. Tutti i calcoli combinatori sono interi.
    """
    binom = [[1]]
    for i in range(1, n + 1):
        row = binom[-1]
        binom.append([1] + [row[j - 1] + row[j] for j in range(1, i)] + [1])
    totale = 0
    for m in range(n // 2 + 1):
        r = n - m
        if m*m + r*r < soglia:
            continue
        if minimo_tris(m) + minimo_tris(r) >= soglia:
            favorevoli = 3**n
        else:
            sx = tris(m, binom)
            dx = sx if m == r else tris(r, binom)
            j = len(dx)
            somma = favorevoli = 0
            for q, peso in sx:
                while j and q + dx[j - 1][0] >= soglia:
                    j -= 1
                    somma += dx[j][1]
                favorevoli += somma * peso
        totale += (1 if m == r else 2) * binom[n][m] * favorevoli
    return totale
