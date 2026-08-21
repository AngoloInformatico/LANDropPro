# Sicurezza

Il server ascolta sulla rete locale e non apre porte verso Internet. I percorsi ricevuti vengono normalizzati, rifiutano assoluti, `..`, null byte e unità Windows, poi vengono risolti dentro la destinazione autorizzata. La stessa verifica di confinamento protegge la cartella dei download; i collegamenti simbolici non vengono esposti né inseriti negli ZIP. La scrittura avviene tramite file temporaneo.

La configurazione Docker monta soltanto `/DATA/downloads` del server in `/zimaos/downloads`. Il selettore web non può risalire oltre questa radice e mostra soltanto directory reali, escludendo i collegamenti simbolici. Il resto del filesystem ZimaOS non viene esposto al container.

Il PIN può essere impostato dalla dashboard server o con `LANDROP_PIN`. Dopo la verifica il browser riceve una sessione casuale, temporanea e HttpOnly: il PIN non viene usato come token nelle richieste. Invio, elenco e download richiedono la stessa autorizzazione. Il PIN configurato viene conservato nel file locale delle preferenze e non deve essere incluso nel repository. HTTPS non è attivato per impostazione predefinita; sulle LAN non fidate è consigliata una rete isolata o un reverse proxy TLS locale.
