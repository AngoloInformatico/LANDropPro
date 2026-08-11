# Sicurezza

Il server ascolta sulla rete locale e non apre porte verso Internet. I percorsi ricevuti vengono normalizzati, rifiutano assoluti, `..`, null byte e unità Windows, poi vengono risolti dentro la destinazione autorizzata. La stessa verifica di confinamento protegge la cartella dei download; i collegamenti simbolici non vengono esposti né inseriti negli ZIP. La scrittura avviene tramite file temporaneo.

Il PIN può essere impostato dalla dashboard server o con `LANDROP_PIN`. Dopo la verifica il browser riceve una sessione casuale, temporanea e HttpOnly: il PIN non viene usato come token nelle richieste. Invio, elenco e download richiedono la stessa autorizzazione. Il PIN configurato viene conservato nel file locale delle preferenze e non va committato. HTTPS non è attivato di default: su una LAN non fidata usa una rete isolata o un reverse proxy TLS locale.
