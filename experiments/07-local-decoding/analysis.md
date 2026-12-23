
# Analisi S07 (esclusivamente offline)

Input canonico: il piano congelato normalizzato scritto dal runner e il rispettivo trials.jsonl. Non usare dati storici S05 per il contrasto di temperatura. Non invoca un backend e non modifica i sorgenti. Scrive summary.json, report.md e calibration.svg in una directory **nuova**.

```sh
# verifica di codice e attese del piano, nessuna richiesta
python3 -B experiments/07-local-decoding/test_analysis.py
python3 -B experiments/07-local-decoding/analyze.py \
  --plan experiments/07-local-decoding/plan.json --out /tmp/nuovo-s07-dry-analysis

# solo dopo una raccolta autorizzata, in una directory che non esiste
python3 -B experiments/07-local-decoding/analyze.py \
  --plan local-runs/S07/plan.json --results local-runs/S07/trials.jsonl \
  --out local-runs/S07-analysis
```

Per un replay eventualmente raccolto in file separati, aggiungere `--replay-plan <piano-del-replay> --replay-results <trials-del-replay>`. L’analisi rifiuta riferimenti a ID mancanti o replay con prompt, opzioni o seed diversi; non somma i replay alle nuove estrazioni. Un esito coincidente misura una lettera accettata, non byte nascosti né un decoder deterministico. Se opzioni / modello / runtime noti sono incompatibili, non si valuta la corrispondenza.

## Cosa riportare
- Unità = richiesta registrata per prompt. La griglia incrocia mapping A/B, composizione e temperatura; si conserva il denominatore pianificato, il numero di righe, gli stati not_run / not_logged e i tentativi registrati, più i conteggi A/B, rosso/blu e validità. Non si presume che un errore significhi effettiva ricezione del servizio.
- La TVD è calcolata sui soli esiti validi; a parte gli estremi su tutti i pianificati se tutti i mancanti fossero blu oppure rossi. Nel grafico i punti sono solo frequenze valide e le barre solo gli estremi dei mancanti; non sono intervalli di confidenza. Nessun test di significatività e nessuna assunzione i.i.d. come fatto. Riferimento: [Sadeghi et al., CaliBench, §3.4.1](https://arxiv.org/html/2608.16829#S3.SS4.SSS1).
- Contrasto per stato e mapping fissi, temperatura richiesta diversa, altre opzioni richieste uguali: differenza nella quota rossa e nella TVD, con differenza degli estremi per i mancanti. Non è un confronto abbinato per seed; gli stessi seed richiesti solo nei replay. I contrasti incompatibili nel log (modello/digest/versione oppure configurazione delle opzioni non-T) vengono omessi. Echo delle opzioni richieste e opzioni effettivamente applicate sono proprietà diverse. Il runner attuale registra le prime, non certifica le seconde.
- L’uscita massima di un token e gli stop possono incidere sull’idoneità della risposta. Non trasformiamo arbitrariamente un errore di lunghezza in un esito. Non confrontiamo la frequenza su un sottoinsieme valido come se fosse automaticamente rappresentativa di tutti i tentativi.

## Logprob (diagnostica; non disponibile come distribuzione completa dal runner standard)

[Ollama documenta top_logprobs come i token più probabili](https://docs.ollama.com/api/generate), non attesta che contenga il vocabolario, le varianti di spazio, o una distribuzione pre-campionamento. L’adattatore attuale conserva traccia e posizione dell’output ma non ID verificati, semantica pre/post sampling o allineamento al primo token della risposta visibile. Il file di analisi indica copertura top-k quando presente, ma **non** usa quelle liste come massa del vocabolario o come distribuzione A/B, nemmeno se entrambi i simboli sono visibili.

Opzione `--scores <sidecar.jsonl>` per un eventuale scorer strumentato, indipendente; per protocollo attuale non fornisce alcun dato. Ogni riga deve avere l’id del trial, scope = first_response_token, semantics = pre_sampler_softmax / post_sampler / unknown, normalized = true, exact_prefix_verified = true, label_token_sets_complete = true, label_token_ids (A/B con tutti gli ID disgiunti verificati nel medesimo contesto), tokens (coppie token_id/logprob naturale finito e univoco). La voce exhaustive_vocabulary = true è un’attestazione del produttore, non viene dedotta da top-k o dal fatto che A/B compaiano. L'analizzatore richiede anche il controllo numerico della somma a uno. Non impostare attributi non dimostrati. La dicitura conditional_rosso si riferisce solo al colore codificato dal primo token condizionatamente all’appartenenza ai token A/B ammessi in quello specifico scope.

Per una distribuzione normalizzata **troncata**, se a e b sono masse osservate dei due gruppi ammessi e r è tutta la massa non riportata, massa A/B in [a+b, min(1,a+b+r)], quota condizionale A in [a/(a+b+r), (a+r)/(a+b+r)] se definita. Questi sono limiti conservativi (non rinormalizziamo il top-k). Se la lista è attestata completa e coerente, la massa è a+b e la quota condizionale A è a/(a+b); resta assente se a+b=0. Neanche questi valori identificano, da soli, la stringa finale valida o le frequenze del benchmark. Una semantica unknown rimane unknown anche con pochissimo residuo.

