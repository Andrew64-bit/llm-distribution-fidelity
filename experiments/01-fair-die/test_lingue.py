"""Confronto fra le distribuzioni delle sei facce in due lingue.

Il test condiziona sui totali per faccia e sulle numerosità dei due gruppi.
Sotto l'ipotesi nulla le etichette di lingua devono essere scambiabili.
I confronti multipli fra modelli possono essere corretti con holm().
"""
from math import comb

__test__ = False  # Modulo di analisi. Evita la raccolta automatica con pytest.


def test_lingue(a, b):
    """Restituisce (TV osservata, p esatto) per due sequenze di 6 conteggi.

    TV = metà della somma delle differenze assolute fra le frequenze relative.
    Il valore p conta anche le assegnazioni a pari distanza dall'ipotesi nulla.
    I due gruppi possono avere numerosità diverse, purché entrambe positive.
    """
    a, b = tuple(a), tuple(b)
    if len(a) != 6 or len(b) != 6 or any(type(x) is not int or x < 0 for x in a + b):
        raise ValueError("Occorrono sei conteggi interi non negativi per lingua.")
    n, m = sum(a), sum(b)
    if not n or not m:
        raise ValueError("Ciascuna lingua richiede almeno un lancio valido.")
    if n > m:
        a, b, n, m = b, a, m, n

    # La somma degli scarti positivi equivale alla metà della somma dei
    # valori assoluti. Il fattore n*m evita ogni arrotondamento nel test.
    soglia = sum(max(0, m * x - n * y) for x, y in zip(a, b))
    if soglia == 0:
        return 0.0, 1.0
    totale = n + m
    residui = totale
    favorevoli = 0
    stati = {(0, 0): 1}  # (lanci della prima lingua già assegnati, scarto) -> peso
    for t in sorted(x + y for x, y in zip(a, b) if x + y):
        residui -= t
        # Fra i t lanci con questa faccia, x ricevono la prima lingua.
        pesi = [comb(t, x) for x in range(min(n, t) + 1)]
        scarti = [max(0, totale * x - n * t) for x in range(len(pesi))]
        completamenti = [comb(residui, r) for r in range(min(n, residui) + 1)]
        nuovi = {}
        for (assegnati, scarto), peso in stati.items():
            liberi = n - assegnati
            for x in range(max(0, liberi - residui), min(t, liberi) + 1):
                r = liberi - x
                s = scarto + scarti[x]
                # Lo scarto aggiuntivo non supera m*r. Se anche il minimo
                # raggiunge la soglia, contiamo tutte le estensioni insieme.
                if s + m * r < soglia:
                    continue
                w = peso * pesi[x]
                if s + max(0, totale * r - n * residui) >= soglia:
                    favorevoli += w * completamenti[r]
                else:
                    chiave = (assegnati + x, s)
                    nuovi[chiave] = nuovi.get(chiave, 0) + w
        stati = nuovi
    return soglia / (n * m), favorevoli / comb(totale, n)


def holm(ps):
    """Corregge i valori p con il metodo di Holm e conserva l'ordine iniziale."""
    ps = [float(p) for p in ps]
    if any(not 0 <= p <= 1 for p in ps):
        raise ValueError("Ogni valore p deve essere compreso fra 0 e 1.")
    k = len(ps)
    corretti = [0.0] * k
    massimo = 0.0
    for j, i in enumerate(sorted(range(k), key=ps.__getitem__)):
        massimo = max(massimo, min(1.0, (k - j) * ps[i]))
        corretti[i] = massimo
    return corretti
