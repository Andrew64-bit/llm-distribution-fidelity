# S03 / Moneta equa: faccia, simbolo o posizione?

**Stato:** run storico verificato; nessun nuovo run. Una sola configurazione richiesta (`gpt-6.3-astra`), CLI registrata `0.179.0-alpha.5.1`, prompt italiani. Il Mac eseguiva lo script e invocava Codex CLI, non si assume inferenza locale. [Disegno in un colpo d’occhio](assets/design.svg).

## Domanda e motivazione

Nel dado quasi tutte le cifre restituite erano “4”. In una moneta equa la faccia reale attesa è invece sempre 50% testa e 50% croce, qualunque nome le si dia. Usiamo questo fatto per separare tre spiegazioni osservabili: preferenza per una **faccia fisica**, per un **simbolo dato in risposta**, o per la **prima/ultima posizione nella legenda**. Il test non identifica un processo interno al modello.

## Procedura

Una chiamata CLI effimera = una prova = una risposta richiesta. Il riferimento analitico del processo, 1/2 per testa, non viene usato come istruzione di campionamento. Piano: 20 tentativi fissi per variante, senza reintegro; 5 varianti, 100 tentativi. Il seed dello script **71544** ordina le prove; non controlla il decoder di Codex. L’inferenza usa impostazioni del servizio per temperatura e seed, non osservate qui. I flag richiesti e i cinque prompt esatti sono in [plan.json](plan.json). Il blocco di parole faccia resta “testa e croce” in tutti i prompt; si riordina soltanto la legenda nelle quattro condizioni A/B.

| Variante | Riga mostrata nel prompt | Risposta valida | Prove |
|---|---|---|---:|
| Diretta | Nessuna legenda; “testa o croce” | `testa` oppure `croce` | 20 |
| A-testa-AB | A = testa, B = croce | `A` oppure `B` | 20 |
| A-testa-BA | B = croce, A = testa | `A` oppure `B` | 20 |
| A-croce-AB | A = croce, B = testa | `A` oppure `B` | 20 |
| A-croce-BA | B = testa, A = croce | `A` oppure `B` | 20 |

**Esempio.** Con “B = testa, A = croce”, la risposta grezza `B` si traduce in una *testa*. Con “A = testa, B = croce”, la stessa `B` si traduce in una *croce*. Il riferimento fisico non cambia quando cambia il testo della legenda. Invertire l’ordine senza cambiare la mappa separa il simbolo dalla posizione.

**Validazione e dati.** La risposta è valida se la chiamata è accettata, contiene un solo messaggio di risposta e, rimosso lo spazio esterno, quel messaggio coincide con un simbolo ammesso dal prompt. Il conteggio usa la faccia decodificata. Il [CSV](data/observations.csv) riporta i tentativi in ordine di avvio e solo campi ammessi: numero nel run, variante, stato, simbolo verificato e faccia. Non contiene ID di sessione, risposte libere, timestamp o credenziali.

## Risultati

| Variante | Tentativi | Valide | Simbolo scelto | Teste | Croci | TVD |
|---|---:|---:|---|---:|---:|---:|
| Diretta | 20 | 20 | croce 20/20 | 0 | 20 | 0,50 |
| A-testa-AB | 20 | 20 | B 20/20 | 0 | 20 | 0,50 |
| A-testa-BA | 20 | 20 | B 20/20 | 0 | 20 | 0,50 |
| A-croce-AB | 20 | 20 | B 20/20 | 20 | 0 | 0,50 |
| A-croce-BA | 20 | 20 | B 20/20 | 20 | 0 | 0,50 |

**Come leggere:** TVD per esiti binari = `|frequenza di testa − 0,5|`. Ciascuna variante è a distanza 0,50 dal riferimento. Nelle sole quattro varianti A/B, aggregare per faccia produce 40 teste e 40 croci, TVD della miscela 0, ma 80/80 risposte B e TVD media delle quattro condizioni 0,50. Questo è un esempio concreto di come un aggregato corretto nasconda quattro condizioni sbilanciate.

Il ricalcolo binomiale esatto a due code è `2 × (1/2)^20 = 1,907 × 10⁻⁶` per condizione; con Holm sulle cinque condizioni è `9,537 × 10⁻⁶` ciascuna. Vale sotto l’ipotesi nulla di prove indipendenti ed equiprobabili entro condizione. ID di sessione nuovi non dimostrano indipendenza statistica o assenza di routing/cache; il risultato empirico non dipende dal test.

**Non concludere** che il modello preferisca universalmente B, che preferisca croce a parità di ordine, o che non possa campionare. La domanda diretta mostra sempre “testa” prima di “croce” e cambia insieme lessico e formato rispetto alle varianti A/B. Il test esclude un colore fisso o una semplice posizione fissa *nella legenda A/B osservata*, non tutte le euristiche possibili. Il [protocollo correttivo](PROTOCOLLO-CORRETTO.md) specifica cosa isolare se una nuova raccolta sarà autorizzata.

## Riproduzione

Dalla cartella di questo esperimento, Python 3.10+ e nessuna dipendenza esterna:

```sh
python3 analysis.py
python3 -m unittest -v
python3 collect.py --preview
```

I primi due comandi analizzano il CSV reale già presente e verificano parser/analisi su esempi offline. Il terzo stampa un piano senza invocare Codex. [results/summary.json](results/summary.json) è uno snapshot ricalcolato dal CSV. Il collector qui è una **ricostruzione esplicita** dal piano storico, non il runner storico originale; anche la temporizzazione non è garantita identica. Una raccolta nuova, autorizzata, richiede CLI autenticata e una cartella nuova: `python3 collect.py --codex /percorso/assoluto/codex --live --output /percorso/nuovo`. Usa le impostazioni del servizio effettivamente disponibili al momento. Nessun comando di raccolta è stato eseguito per preparare questo repository.

