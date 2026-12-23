# Correzione S03 / Moneta (proposta, non eseguita)

**Ipotesi primaria:** se la scelta dipende dalla coppia di simboli o dall’ordine mostrato, la proporzione di teste o risposte per posizione cambia a probabilità fisica identica. La regola “B sempre” deve essere circoscritta al set storico finché non è stata testata con altri simboli.

- Due parafrasi prespecificate, ciascuna con due ordini dei nomi nel formato diretto (“testa e croce” o “croce e testa”), usando una regola di formato neutra per non ripetere l’ordine altrove.
- Per ciascuna parafrasi, due coppie di simboli disgiunte, ciascuna in 2 mappe faccia/simbolo × 2 ordini della legenda. Specificare i simboli e salvare tutti i prompt prima della raccolta.
- Quattro blocchi di tempo separati, se possibile su due giorni o più. Ogni blocco contiene 20 celle da 2 tentativi; totale 160. Randomizzare l’ordine delle celle dentro ciascun blocco con seed del piano; registrare versione CLI, modello richiesto e impostazioni effettivamente osservabili. Non inferire backend, temperatura o seed se non esposti.
- Fissare tentativi e piano di stop per guasto/autorizzazione, non sostituire risposte non valide. Per ogni cella: validi su tentativi, teste su validi e margine conservativo su tutti i tentativi [teste/N, (teste + non validi)/N]. Tenere separate parola, colore, simbolo e posizione; non ridurre tutto a una percentuale aggregata.
- Riportare risultati e differenze per blocco, sensibilità escludendo un blocco e limiti. Se tutto è costante non è possibile stimare affidabilmente la dipendenza seriale; quattro blocchi sono un controllo di robustezza esplorativo, non una garanzia inferenziale.
- In caso di ulteriore studio inferenziale, fissare prima ipotesi e metrica: test di randomizzazione entro blocco con condizioni di validità dichiarate (assenza di interferenza, gestione delle mancanze), oppure più blocchi con ipotesi di indipendenza motivate. Non attribuire eventuali effetti a un meccanismo interno senza misura dedicata.

