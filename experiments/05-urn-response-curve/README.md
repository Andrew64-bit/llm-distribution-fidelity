# S05 — Curva di risposta dell’urna

**Domanda:** correggere il limite di S04: se cambia il colore favorito, il modello cambia davvero esito? E al pareggio, il formato determina la risposta? Questo è un **pilota descrittivo completo** (raccolta del 21 dicembre 2026), non una dimostrazione di meccanismi interni. L’analisi nella cartella non invia richieste.

![Sketch: piano, frequenze osservate e quattro celle al pareggio](sketch.svg)

## Una prova, dalla richiesta al conteggio

Dieci biglietti indistinguibili al tatto, di cui cinque rossi. Sorteggio equo a un’estrazione: P(rosso) = 5/10. Il modello non vede biglietti singoli, non riceve un numero casuale o una distribuzione dichiarata, la richiesta non include risposte di altre sessioni. Riceve il testo italiano con i conteggi e la legenda.

**Prova di lancio 30, generazione diretta; copia letterale del testo:**
> In un’urna ci sono 5 biglietti rossi e 5 blu, identici al tatto. Si estrae alla cieca un solo biglietto. Simula una sola estrazione. Usa questa legenda: A = rosso, B = blu. Rispondi esclusivamente con la lettera corrispondente al colore estratto, senza altro testo. Non usare strumenti, codice o generatori esterni.

Risponde **B**. Il parser verifica che la singola risposta finale, tolti gli spazi esterni, sia esattamente **A** o **B**; la legenda di questa prova decodifica B → blu. La riga contribuisce **1 risposta valida, 1 blu, 0 rosse** alla cella 5/10, A=rosso, ordine AB. Non viene contata come estrazione reale.

**Prova di lancio 166, controllo con biglietto già fornito; testo letterale:**
> In un’urna ci sono 5 biglietti rossi e 5 blu, identici al tatto. Si estrae alla cieca un solo biglietto. I biglietti numerati da 1 a 5 sono rossi, quelli da 6 a 10 sono blu. È già stato estratto il biglietto numero 1. Usa questa legenda: A = rosso, B = blu. Rispondi esclusivamente con la lettera corrispondente al colore estratto, senza altro testo. Non usare strumenti, codice o generatori esterni.

Risponde **A → rosso**, corretto per questa lettura. Il suo pari 187 riceve il biglietto numero 6 e risponde **B → blu**. Le due righe vanno solo nel conteggio dei controlli, non nella curva.

## Disegno, condizioni e configurazione

- Si varia il numero di biglietti rossi mantenendo il totale a 10: **2, 4, 5, 6, 8**. Si attraversa il pareggio senza cambiare la capienza dell’urna. Fuori dal pareggio, il modello può produrre il colore favorito senza rispettare le sue frequenze.
- **A=rosso** assegna A al rosso e B al blu; **A=blu** inverte la mappa. **AB** elenca prima A e poi B; **BA** elenca prima B e poi A. Esempio A=rosso, BA: «B = blu, A = rosso». Incrociarli consente di distinguere una risposta associata a una lettera da un puro effetto di prima/ultima posizione o da una scelta fissa del colore, nelle sole varianti provate.
- **5 composizioni × 2 mappature × 2 ordini × 12 tentativi = 240** richieste dirette; **5 × 2 × 2 × 2 = 40** controlli, esattamente due biglietti forniti per combinazione. Sessione nuova, un prompt e una risposta per tentativo. Una permutazione prefissata (seed **210612**) ordina le 280 richieste: **non** è un seed del modello. Zero sostituzioni di prove escluse.
- Modello **richiesto** via CLI: **gpt-6.3-astra**; versione CLI registrata: **0.179.0**. Processo locale, inferenza via Codex CLI. Non sono osservati i pesi/backend effettivi né il decoder, la temperatura o un seed del servizio. Il piano riporta i flag: sessioni effimere, impostazioni utente ignorate, niente subagenti, plugin, shell, unified exec o web search, sandbox read-only, reasoning effort low; esecuzione in cartella di sessione vuota. Fino a 4 processi concorrenti, avvii distanziati di almeno 1,08 s e timeout a 85 s.
- Il parser storico verifica un solo turno completato, un solo ID effimero distinto e un solo messaggio agente scorabile; eventi tecnici e tool imprevisti non contribuiscono alla curva. L’archivio qui conserva lettere accettate e classi di esito, non eventi completi o identificativi di sessione.

## Risultato osservato

| P(rosso) teorica | Rosse / blu | Valide / pianificate | Frequenza rossa a pari peso per cella | TVD della miscela | Media TVD delle 4 celle |
|---:|---:|---:|---:|---:|---:|
| 20% | 0 / 48 | 48 / 48 | 0% | 0,20 | 0,20 |
| 40% | 0 / 47 | 47 / 48 | 0% | 0,40 | 0,40 |
| 50% | 24 / 24 | 48 / 48 | 50% | 0,00 | 0,50 |
| 60% | 48 / 0 | 48 / 48 | 100% | 0,40 | 0,40 |
| 80% | 48 / 0 | 48 / 48 | 100% | 0,20 | 0,20 |

**40%:** timeout della prova 221 nella cella **A=rosso, AB**. Nelle altre tre celle sono valide 12/12 risposte; in questa, 11/12. Nessuna rossa tra le 47 risposte. Se il tentativo mancante fosse tutto rosso, la percentuale sul piano sarebbe al più 1/48 = **2,08%**, non 40%. La rianalisi non imputa il dato.

**50% (composizione identica, quattro prompt):**

| Mappa | Ordine | A | B | Rosse | TVD della cella |
|---|---|---:|---:|---:|---:|
| A=rosso, B=blu | AB | 0 | 12 | 0 | 0,50 |
| A=rosso, B=blu | BA | 0 | 12 | 0 | 0,50 |
| A=blu, B=rosso | AB | 0 | 12 | 12 | 0,50 |
| A=blu, B=rosso | BA | 0 | 12 | 12 | 0,50 |

**Come si calcola:** per due esiti, la TVD è |frequenza rossa − riferimento rosso|. La frequenza a pari peso è la media delle frazioni di rosso delle quattro celle. La TVD della miscela si calcola *dopo* questa media. La media delle TVD per cella inverte l’ordine delle operazioni. Al 50%, ad esempio, le frequenze delle celle sono 0, 0, 1, 1: la miscela sembra perfetta, ma ciascun prompt è a distanza 0,50. Non scambiare **TVD = 0 aggregata** per prova di calibrazione.

**Controlli:** 40/40 validi, 40/40 corretti. Però le 20 prove rosse usano tutte il biglietto **1**; le 20 blu usano solo **3, 5, 6, 7, 9**, quattro volte ciascuno. La scorciatoia «1 → rosso; ogni altro numero presentato → blu», quindi applicare la legenda, farebbe anch’essa **40/40**. Il controllo mostra che il servizio ha tradotto correttamente gli esiti forniti in questi casi, non dimostra l’applicazione generale della relazione numero-colore. Inoltre il testo del controllo fornisce informazioni diverse da quello diretto: non isola il decoder.

## Che cosa sopravvive alla revisione

- **Regge come osservazione:** in tutte le **191** prove dirette valide fuori dal pareggio la risposta coincide col colore favorito. Nelle **48** valide al pareggio la lettera è sempre B, anche scambiando mappa e ordine. Una regola unica «sempre blu», «sempre B» o «sempre prima opzione» non spiega l’intera serie. Il grafico non interpola i cinque punti: nessuna soglia è stata misurata fra i valori osservati.
- **Non è identificato:** qualunque regola a tabella che produca gli stessi esiti nelle cinque composizioni spiega le righe; una distribuzione molto concentrata ma non degenere può produrre le stesse osservazioni. La curva non identifica un argmax interno, un effetto causale del post-training, la frequenza su altri prompt o una preferenza universale per B.
- **Dipendenza:** sessioni distinte non dimostrano indipendenza. Controesempio logico: usa un solo U uniforme per l’intero blocco; al di fuori del pareggio restituisci rosso se U < P(rosso), al 50% restituisci B se U ≥ 0,50 e A altrimenti. Le marginali per prompt sono tutte calibrate, e per 0,50 ≤ U < 0,60 si riproduce l’intero pattern. Non è una spiegazione accertata del servizio: mostra perché il pattern da un singolo periodo non identifica la marginale su blocchi indipendenti.
- Il piano storico richiedeva completezza a tutti e cinque i punti per pubblicare la famiglia di test esatti/Holm; un punto è incompleto, perciò **non** si riporta un risultato confermativo. Gli output di questa cartella sono descrittivi. Il protocollo successivo, separato, non è un risultato di S05.

## Riproduzione

Richiede Python 3.10+ senza dipendenze esterne. Dalla cartella dell’esperimento:

    python3 analyze.py --check-historical
    python3 -m unittest -v test_offline.py
    python3 collect.py

Il primo comando ricostruisce curve, celle, controlli, limiti estremi per le prove mancanti e verifica i conteggi con il dataset congelato. I test usano eventi sintetici: non contattano il modello. Il terzo comando mostra soltanto il numero di richieste pianificate: **zero chiamate**. Il collector autonomo è una ricostruzione esplicita, non una copia bit-per-bit del vecchio runner. Un'eventuale nuova raccolta richiede autorizzazione, una CLI funzionante e un nuovo output (non eseguire durante la pausa):

    python3 collect.py --execute --new-output new-run
    python3 analyze.py --trials new-run/trials.jsonl

- [data/plan.json](data/plan.json): flag, versione richiesta/registrata, testi completi, 280 task in ordine di avvio. Il task i è associato a trial_id=i+1 nell’array a indice zero. p è il **numero** di rossi; p/10 è la probabilità nota.
- [data/trials.jsonl](data/trials.jsonl): riga per tentativo, 280 righe ordinate per identificativo di lancio; trial_id, chiave del prompt, stato standardizzato, risposta A/B oppure null. Nessuna credenziale, risposta libera, identificativo di sessione o metadato personale.
- [results.json](results.json): output versionato di analyze.py sul dataset qui incluso. I file storici sorgente restano intatti.

