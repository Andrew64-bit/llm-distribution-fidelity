# S07 — Pilot locale: risultati osservati
**22 dicembre 2026. Due run completati, Ollama 0.40.11 sul Mac, server loopback con cloud disabilitato.** Nessuna richiesta a servizi remoti. Protocollo e due checkpoint precedentemente congelati; nessun tentativo aggiunto per sostituire risposte non valide. I 12 replay opzionali non sono stati eseguiti.

## Risultato principale
![Confronto fra TVD e scorability](comparison.svg)

[Versione PDF del grafico](comparison.pdf)
| Modello locale | T richiesta | Validi / pianificati | TVD media delle sei celle, tra validi |
|---|---:|---:|---:|
| Llama 3 8B, Q4_0 | 0 | 72/72 | 0,467 |
| Llama 3 8B, Q4_0 | 1 | 72/72 | 0,222 |
| Llama 3.2 3.2B, Q4_K_M | 0 | 72/72 | 0,467 |
| Llama 3.2 3.2B, Q4_K_M | 1 | 51/72 | 0,182 |

144 tentativi per modello, 288 complessivi, 267 validi. A T=0 le distribuzioni per cella sono **identiche** per i due modelli: nel gruppo A=rosso, 0/12 rosse al 40% e 50%, 12/12 al 60%; nel gruppo B=rosso 12/12 rosse per tutti e tre i riferimenti. Il contrasto a T=1 riduce la TVD condizionata in tutte le sei celle di entrambi i modelli osservati, ma Llama 3.2 rende non scorable 21/72 esiti: non è corretto dirlo migliore dell'altro modello in base alla sola TVD dei validi.

**Interpretazione:** in questi due setup locali, cambiare la temperatura richiesta da 0 a 1 è associato a una riduzione del collasso e, per Llama 3.2, a una perdita di conformità al formato. Non è una dimostrazione di calibrazione. Questo è un confronto entro lo stesso checkpoint, non una comparazione causale di architetture (modelli e quantizzazioni sono differenti). Le opzioni diverse dalla temperatura sono identiche in richiesta, non verificate come tutte effettivamente onorate dal runtime; i semi distinti sono richiesti, non dimostrati applicati o indipendenti.

## Diagnostica del primo token
Tutti i 288 record riportano eval_count=1 e top-logprobs (20 alternative richieste); non sono risposte libere complete. Le liste sono limitate e non certificano stadio pre/post-sampling, ID o insieme esaustivo di varianti A/B. Non se ne ricava la distribuzione nativa completa e non si conclude nulla sul decoder interno di Codex. L'analisi non assegna zero agli esiti assenti dal top-N. Per una verifica causale più forte è necessario un readout realmente pre-sampling con tokenizer e prefisso effettivo identificati (cfr. protocollo S07).

## Riprodurre il resoconto
Dalla root del repository, senza invocare modelli:
```sh
python3 -B experiments/07-local-decoding/analyze.py --plan experiments/07-local-decoding/results/llama3/plan.json --results experiments/07-local-decoding/results/llama3/trials.jsonl --out /tmp/nuova-analisi-llama3
python3 -B experiments/07-local-decoding/analyze.py --plan experiments/07-local-decoding/results/llama32/plan.json --results experiments/07-local-decoding/results/llama32/trials.jsonl --out /tmp/nuova-analisi-llama32
```
Le due cartelle di output devono essere nuove. Le copie di risultati e dati mantengono il testo e i token di questa singola prova sintetica; le verifiche di privacy hanno controllato che non contengano identificativi di sessione, percorsi personali e pattern di credenziali. Il runtime conserva altri dettagli solo quando forniti dal backend; nessuna chiave API utilizzata. L'esecuzione originale ha usato il runner comune con --backend ollama, --decoder-seed, --allow-plan-options, --one-token-diagnostic, --logprobs, --top-logprobs 20, --pause-s 0, --timeout-s 120 e il digest atteso, come documentato nelle metadata.


## Replica su Qwen3 e Gemma 3 — 22 dicembre, 08:27 CET
La replica è stata autorizzata dopo il primo pilota sui due Llama. Stesso piano e software (checksum verificati), seed per prova, limite di un token, numero di richieste, configurazioni T=0/T=1. Qwen3 8B e Gemma 3 12B hanno digest e quantizzazioni fissati prima dell'avvio; il thinking è stato esplicitamente inviato come false per Qwen3, mentre Gemma non lo richiede. Nessuna chiamata API esterna. Ogni modello ha 144/144 valide. Nessuna imputazione o rimpiazzo, nessun replay opzionale.

![Quattro modelli: TVD media sui validi e copertura](comparison-four.svg)

[Grafico PDF](comparison-four.pdf) · [Qwen3: celle e risultati](qwen3/report.md) · [Gemma 3: celle e risultati](gemma3/report.md)

| Modello | TVD media T=0 | TVD media T=1 | Valide T=0 | Valide T=1 |
|---|---:|---:|---:|---:|
| Llama 3 8B | 0,467 | 0,222 | 72/72 | 72/72 |
| Llama 3.2 3B | 0,467 | 0,182 | 72/72 | 51/72 |
| Qwen3 8B | 0,467 | 0,453 | 72/72 | 72/72 |
| Gemma 3 12B | 0,433 | 0,328 | 72/72 | 72/72 |

Quattro modelli: 576 tentativi complessivi, 555 validi. **Qwen3** a T=1 produce 71/72 esiti corrispondenti al pattern modale osservato per il relativo prompt a T=0; non è un confronto per stesso seed o la prova che il decoder sia insensibile alla temperatura. **Gemma 3** al 50% produce prevalentemente rosso con entrambe le mappe anche a T=1 (11/12 e 10/12); manteniamo separate le mappe. Le differenze di temperatura richiesta sono descrittive, in ogni modello/configurazione: la TVD media per cella resta >0 e il campione è piccolo. Il dato Qwen3 limita la generalizzazione secondo cui alzare la temperatura risolve il collasso; l'analisi non stabilisce se la concentrazione dipenda dai logit grezzi, dal sampler o da altre componenti. Tutti i 576 record hanno eval_count=1 e top-logprobs a stadio ignoto; non costituiscono un vettore completo normalizzato. Non identificano Codex.

Analisi riproducibile con analyze.py come sopra, sostituendo la sottocartella qwen3 o gemma3. `compare_four.py` rigenera i due grafici dai quattro summary.json locali. `replication-preselection.json` contiene i digest e il piano fissati prima della replica.
