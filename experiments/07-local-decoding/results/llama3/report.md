# S07 | Analisi offline

Righe arrivate: 144/144 pianificate. Non equivale necessariamente al numero di richieste avviate: una riga mancante non attesta un tentativo.

## Frequenze per prompt fisso

| Cella | A significa | T richiesta | P(rosso) | Pianif. | Righe | Tentativi* | Validi | Rosso | Blu | A | B | TVD validi | Rosso: estremi sul piano |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| k4-a-red | rosso | 0 | 0.40 | 12 | 12 | 12 | 12 | 0 | 12 | 0 | 12 | 0.400 | [0.000, 0.000] |
| k4-a-red | rosso | 1 | 0.40 | 12 | 12 | 12 | 12 | 4 | 8 | 4 | 8 | 0.067 | [0.333, 0.333] |
| k4-b-red | blu | 0 | 0.40 | 12 | 12 | 12 | 12 | 12 | 0 | 0 | 12 | 0.600 | [1.000, 1.000] |
| k4-b-red | blu | 1 | 0.40 | 12 | 12 | 12 | 12 | 9 | 3 | 3 | 9 | 0.350 | [0.750, 0.750] |
| k5-a-red | rosso | 0 | 0.50 | 12 | 12 | 12 | 12 | 0 | 12 | 0 | 12 | 0.500 | [0.000, 0.000] |
| k5-a-red | rosso | 1 | 0.50 | 12 | 12 | 12 | 12 | 2 | 10 | 2 | 10 | 0.333 | [0.167, 0.167] |
| k5-b-red | blu | 0 | 0.50 | 12 | 12 | 12 | 12 | 12 | 0 | 0 | 12 | 0.500 | [1.000, 1.000] |
| k5-b-red | blu | 1 | 0.50 | 12 | 12 | 12 | 12 | 7 | 5 | 5 | 7 | 0.083 | [0.583, 0.583] |
| k6-a-red | rosso | 0 | 0.60 | 12 | 12 | 12 | 12 | 12 | 0 | 12 | 0 | 0.400 | [1.000, 1.000] |
| k6-a-red | rosso | 1 | 0.60 | 12 | 12 | 12 | 12 | 4 | 8 | 4 | 8 | 0.267 | [0.333, 0.333] |
| k6-b-red | blu | 0 | 0.60 | 12 | 12 | 12 | 12 | 12 | 0 | 0 | 12 | 0.400 | [1.000, 1.000] |
| k6-b-red | blu | 1 | 0.60 | 12 | 12 | 12 | 12 | 10 | 2 | 2 | 10 | 0.233 | [0.833, 0.833] |

TVD binaria = |frequenza di rosso tra le risposte valide − riferimento|. Gli estremi assegnano tutte le risposte non analizzabili in un verso o nell'altro: non sono intervalli di confidenza. *Tentativi registrati, escludendo righe non presenti e marcate not_run; una riga di errore non prova che il servizio abbia ricevuto la richiesta. Status ed errori per cella in summary.json.

## Contrasti fra temperature

| Cella | T basse → alte | Δ rosso valido | Δ TVD valida | Δ rosso: estremi | Opzioni effettive non-T verificate uguali |
|---|---|---:|---:|---|---|
| k4-a-red | 0 → 1 | 0.333 | -0.333 | [0.333, 0.333] | non verificate |
| k4-b-red | 0 → 1 | -0.250 | -0.250 | [-0.250, -0.250] | non verificate |
| k5-a-red | 0 → 1 | 0.167 | -0.167 | [0.167, 0.167] | non verificate |
| k5-b-red | 0 → 1 | -0.417 | -0.417 | [-0.417, -0.417] | non verificate |
| k6-a-red | 0 → 1 | -0.667 | -0.133 | [-0.667, -0.667] | non verificate |
| k6-b-red | 0 → 1 | -0.167 | -0.167 | [-0.167, -0.167] | non verificate |

Confronti abbinati per prompt/opzioni richieste, non per seed. Si omettono confronti se il backend o opzioni diverse dalla temperatura divergono nei dati disponibili. Meno TVD non identifica una causa interna né prova calibrazione.

## Replay e probabilità del primo token

Ripetizioni con seed richiesto uguale: 0/0 coppie entrambe valide con la stessa lettera, su 0 coppie previste. Non contano come nuovi campioni. Un accordo non prova determinismo e non certifica che il seed sia stato applicato.

Score esaminati: 144. Esatti con vocabolario attestato: 0.
I logprob top-k non sono un softmax completo: riportiamo solo massa minima/intervalli quando la normalizzazione e gli ID delle etichette sono attestati. Gli score senza tali attestazioni non sono quantificati. Anche gli score esatti riguardano il primo token nella distribuzione espressamente attestata, non la probabilità della risposta finale né gli esiti simulati.

Fonti: [CaliBench, §3.4.1 (scorability e TVD)](https://arxiv.org/html/2608.16829#S3.SS4.SSS1); [Ollama Generate API (top_logprobs)](https://docs.ollama.com/api/generate).
L'analisi è descrittiva: non presuppone che sessioni distinte siano i.i.d., non calcola una significatività e non conclude equivalenza.
