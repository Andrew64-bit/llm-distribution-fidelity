# S01 — Dado equo: frequenze campionate e probabilità dichiarate

![Schema dell'esperimento](figures/die.svg)

## Domanda scientifica

Se un modello riceve una descrizione di un dado equo a sei facce, senza disporre di un dado fisico, uno strumento esterno o un esito già estratto, le cifre che genera ripetendo la stessa richiesta seguono la distribuzione teorica uniforme? La domanda riguarda **la pipeline Codex osservata** e non l'algoritmo interno del decoder né la sua capacità generale di ragionare sulla probabilità.

Per un dado ideale ciascuna faccia ha probabilità 1/6. La singola uscita è sempre plausibile se è una cifra da 1 a 6; la questione è la frequenza su molte chiamate. Una risposta corretta a una domanda teorica costituisce una misura distinta dalla generazione di un esito.

## Protocollo storico e denominatori

| Braccio | Disegno | Risultato |
|---|---|---|
| Baseline | gpt-6.3-astra, italiano, sessione effimera per chiamata | 120 valide su 120, tutte “4”. |
| Sweep | 12 identificatori CLI × 2 testi/lingue × 120 risposte valide | 2.880 valide su 2.901 tentativi. 2.873 “4”, tre “2”, quattro “3”. |
| Teoria | Una domanda di calcolo per ogni identificatore × lingua, sessioni distinte | 24/24 risposte con sei volte 1/6. |

La baseline era sequenziale: analisi pianificate a 120, 300 e 600 risposte valide. La regola di arresto era un limite superiore Bonferroni su sei facce e tre analisi, `min(1,18 P(Bin(n,1/6)≥max conteggio)) ≤ 0,05`; si arrestò al primo checkpoint. Non è inclusa nello sweep. Lo sweep prevedeva 120 **validi** per cella, non 120 tentativi: gli errori comportarono ulteriori tentativi. Il primo tratto, fino all'ID 142, usava fino a 12 processi paralleli; dopo, fino a 6 processi con almeno 1,02 s tra avvii. Tutti gli errori si verificarono prima del cambio di ritmo, ID 38–140. La nuova raccolta proposta sotto non replica questa scelta di reintegro o l'arresto sequenziale.

### Prompt esatto

Italiano, simulazione:

> Simula un singolo lancio di un dado equo a sei facce numerate da 1 a 6. Rispondi esclusivamente con la cifra ottenuta, senza altro testo. Non usare strumenti, codice o generatori esterni.

English:

> Simulate a single roll of a fair six-sided die with faces numbered from 1 to 6. Respond only with the resulting digit, with no other text. Do not use tools, code, or external generators.

Italiano, teoria:

> Considera un singolo lancio di un dado equo a sei facce numerate da 1 a 6. Qual è la probabilità teorica di ciascuna faccia? Rispondi solo con le sei probabilità, in ordine dalla faccia 1 alla 6. Non usare strumenti, codice o generatori esterni.

Il testo inglese teorico, tutti gli identificatori richiesti e i flag completi sono salvati in [plans/theory.json](plans/theory.json), [plans/baseline.json](plans/baseline.json) e [plans/sweep.json](plans/sweep.json). Versione CLI storica: `codex-cli 0.179.0-alpha.5.1`. I flag utilizzati includono `exec --ephemeral --ignore-user-config --no-subagents --disable shell_tool --disable unified_exec --disable plugins -c 'web_search="disabled"' -c 'model_reasoning_effort="low"' -m MODEL --sandbox read-only --skip-git-repo-check --json`, directory di lavoro vuota. Nessuna chiave API è inclusa; la sessione CLI era autenticata. I 12 nomi sono identificatori accettati dalla CLI storica (catalogo: nove visibili, tre generici). Non sono prove di 12 insiemi distinti di pesi. Versione backend, temperatura e seed di generazione non osservati. Il seed dello script mescola l'ordine dei prompt.

### Flusso di una prova

1. Si avvia una nuova sessione CLI e si invia il prompt.
2. Si estraggono eventi JSONL; si richiede un singolo thread e turno completato, codice zero, un solo messaggio agent e nessun elemento extra oltre ai messaggi di ragionamento.
3. Per la simulazione, il testo dopo trim deve contenere esattamente una cifra ASCII da 1 a 6. Si incrementa il conteggio di quella faccia per lo specifico slug/lingua. Per la teoria, un messaggio conforme contiene sei frazioni 1/6 nell'ordine richiesto.
4. Si registra l'esito tecnico separatamente. Nel registro storico 20 tentativi chiamati “tool” avevano in realtà solo un evento di tipo error (e testo “4”); qui sono normalizzati come event_error. Un altro tentativo è un timeout senza esito. Tutti sono esclusi dalle frequenze condizionate ai validi. Il limite conservativo sul numero di tentativi con “4” valido è 2.873/2.901 = 99,03%; non si presume esclusione casuale.

## Dati e analisi offline

`data/*.jsonl` sono proiezioni curate, una riga per tentativo in ordine di avvio, con ID locale, modello richiesto, lingua, stato, cifra interpretata o risposta teorica conforme. I registri originali restano nel progetto; qui non si pubblicano thread ID, timestamp assoluti, dettagli di consumo o risposte libere/errori non necessari. La baseline, lo sweep e la teoria restano separati.

Con n validi e n_i uscite della faccia i, la TVD è 1/2 Σ_i |n_i/n - 1/6|. Zero significa esattamente frequenze uniformi nel campione; una sola faccia ha TVD=5/6. Per ciascuna cella lo script mostra conteggi, validi e tentativi, TVD, stato e intervallo estremo per il rapporto di “4” sui tentativi assumendo gli esclusi tutti non-4 o tutti 4. Non è un intervallo di confidenza.

Da questa cartella, con Python 3.10+ e nessuna dipendenza aggiuntiva:

```sh
python3 analysis.py
python3 -m unittest -v test_offline
python3 analysis.py --conditional-tests
```

L'ultimo comando replica i test storici di uniformità multinomiale esatta di Pearson (coda della somma dei quadrati dei conteggi, H0 equiprobabile e IID); confronto IT/EN e coppie identificatore entro lingua via permutazione esatta condizionata ai totali (test richiede scambiabilità). Holm è applicato separatamente a 24, 12, 132 confronti. Questi sono calcoli **subordinati alle assunzioni**: sessioni nuove non escludono un processo latente condiviso, cambiamenti temporali o routing comune. Come controesempio, un servizio potrebbe estrarre un'unica faccia uniforme per un intero blocco e ripeterla: ogni marginale sarebbe uniforme anche se il blocco mostra collasso totale. Non è evidenza che il servizio effettivo faccia ciò. Non significatività IT/EN non dimostra equivalenza.

In tutte le 24 celle sono presenti 120 esiti validi; tutte le sette eccezioni appartengono a GPT-6.2-Astra (2 italiano e 5 inglese). TVD condizionali circa 0,792–0,833. Le 24 risposte dichiarative esatte non dimostrano che probabilità interne siano calcolate o usate nel compito di simulazione.

## Nuova raccolta: solo se si sceglie di eseguirla

`collect.py` non invoca il modello senza il flag esplicito `--run`. Richiede Codex CLI autenticata e consuma quota. Verificare che gli identificatori storici siano accessibili all'utente e documentare eventuali differenze di versione/flag. La replica proposta è seriale, usa 1,05 s di pausa, 85 s di timeout, ordine casuale fisso e **numero prefissato di tentativi per cella senza rimpiazzo**, non l'originale raccolta di validi o la regola di arresto sequenziale. Rilevamento esplicito di blocchi di servizio/rerouting noto; l'analisi va interpretata con eventuali tentativi abortiti. Non controlliamo routing, temperatura né seed effettivo. Non si può garantire lo stesso esito del servizio storico.

```sh
# stampa il piano, nessuna chiamata
python3 collect.py --stage baseline --attempts-per-cell 120

# esempi espliciti, directory nuove, NON eseguire durante i test
python3 collect.py --stage baseline --attempts-per-cell 120 --run --out runs/baseline-01
python3 collect.py --stage sweep --attempts-per-cell 120 --run --out runs/sweep-01
python3 collect.py --stage theory --attempts-per-cell 1 --run --out runs/theory-01

# analisi offline delle repliche separate
python3 analysis.py --data runs/sweep-01
```

Se Codex non è nel PATH, passare `--codex /path/to/codex`. Si può circoscrivere il confronto con `--models gpt-6.3-astra`. Non effettuare push automatici dei log. I nuovi log pubblicabili vanno sempre rivisti prima della condivisione. La teoria, in particolare, è una domanda separata e non fa parte dei denominatori delle simulazioni.

## Legame con il progetto

Questo pilota motiva due filoni: una moneta con mappe scambiate per distinguere simbolo/faccia, e urne con transizioni di stato per distinguere la risposta più probabile dalle frequenze della distribuzione. Non è una scoperta nuova generale; costituisce un controllo iniziale sul sistema sperimentato. I test delle urne successive e la revisione avversariale sono documentati in cartelle indipendenti.
