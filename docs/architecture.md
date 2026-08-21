# Architettura

Il backend FastAPI espone API HTTP e WebSocket. `TransferManager` mantiene in memoria i trasferimenti in ingresso e scrive i dati a blocchi in un file `.part` nella stessa directory della destinazione; `os.replace` completa la scrittura in modo atomico. `SharedFilesManager` confina invece navigazione e download nella seconda cartella scelta dal server; le directory vengono prodotte come ZIP temporanei senza seguire collegamenti simbolici.

Il frontend React/Vite è una webapp separata: in sviluppo usa il proxy Vite verso `127.0.0.1:8765`; in produzione `npm run build` produce `frontend/dist`. `backend/app/static` è un fallback informativo quando la build non è presente.

Nel container Docker, `LANDROP_DIRECTORY_ROOT` definisce l'unica radice esplorabile dalla dashboard. Il browser web elenca e crea esclusivamente sottocartelle confinate in questa radice; percorsi esterni e collegamenti simbolici non vengono esposti. Il selettore nativo rimane disponibile nella versione desktop.

Non è previsto un database: trasferimenti e autorizzazioni sono locali e temporanei. Le preferenze della dashboard (cartelle e PIN) sono conservate in un piccolo file JSON locale.

## Ruoli dell'interfaccia

L'endpoint `/api/status` confronta l'indirizzo IP del dispositivo collegato con gli indirizzi locali del server. Il browser eseguito sul PC ricevente ottiene il ruolo `server` e mostra dashboard, QR Code e impostazioni. Gli altri dispositivi della LAN ottengono il ruolo `client` e, dopo l'eventuale PIN, visualizzano invio e browser dei file condivisi. Gli endpoint di configurazione rifiutano le richieste provenienti dai client remoti.
