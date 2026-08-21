# Changelog

## 1.2.0 — 2026-08-21

- supporto Docker ufficiale con immagine precompilata `landrop-pro.tar` (~87 MB), inclusa nella cartella `Docker/` e separata dal codice sorgente dell'applicazione;
- guida di installazione Docker per ZimaOS, CasaOS, Dockge e Docker Desktop;
- docker-compose YAML pronto all'uso con volumi persistenti e variabili d'ambiente;
- `LANDROP_ALLOW_REMOTE_ADMIN=true` automatico all'interno del container;
- selettore web confinato a `/zimaos/downloads` per creare e scegliere dalla dashboard le cartelle ricevute e condivise;
- apertura automatica della schermata client su smartphone e tablet, anche quando l'amministrazione remota Docker è attiva;
- indirizzo pubblico Docker ricavato dall'accesso del browser, senza mostrare l'IP interno del container nei collegamenti e nel QR Code;
- nuovo file `docs/docker-install.md` con istruzioni passo-passo.

## 1.1.0 — 2026-08-11

- trasferimento bidirezionale con browser dei file condivisi e download cartelle ZIP;
- PIN configurabile dalla dashboard e sessioni client temporanee;
- cartelle server separate per ricezione e condivisione;
- selettore cartella portato in primo piano;
- nuove visualizzazioni client e server nella documentazione.

## 1.0.1 (MVP) — 2026-08-10

- Separazione automatica tra dashboard del PC server e pagina di invio dei client.
- Compatibilità mobile senza dipendenza da `crypto.randomUUID()` e selettori file validi.
- Nuova console desktop compatta con LED rosso/verde, Start/Stop e indirizzo LAN.
- Porta predefinita 8765 con ricerca automatica della prima porta libera.
- Icona coordinata per finestra, taskbar, tray, frontend ed eseguibile Windows.
- Versione, badge e licenza GNU GPLv3 completa allineati alla release MVP.

## 0.2.0 — 2026-08-10

- Console grafica desktop con Start/Stop, porta, destinazione, QR e log.
- Generatore riutilizzabile `GeneraExe.py` e output `dist/LANDropPro.exe`.
- Frontend compatto senza scroll desktop, nuovo schema colori e pulsante circolare.
- Copyright cliccabile verso Angolo Informatico.

## 0.1.0 — 2026-08-10

- Fondamenta FastAPI + React/Vite.
- Trasferimento streaming di file multipli e cartelle.
- QR code, IP LAN, dashboard, progresso WebSocket, checksum e PIN opzionale.
- Licenza GNU GPLv3, documentazione e script di verifica.
