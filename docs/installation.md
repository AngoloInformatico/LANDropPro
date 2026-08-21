# Installazione

## Modalità disponibili

- Il codice sorgente è disponibile nel repository GitHub.
- L'eseguibile Windows `LANDropPro.exe` è disponibile nella sezione **[Releases](../../releases)**.
- La distribuzione Docker completa, compresa l'immagine `landrop-pro.tar`, è contenuta nella cartella **[Docker](../Docker/)** del repository.

Codice sorgente, eseguibile Windows e distribuzione Docker rimangono distinti. La struttura pubblicata del repository riproduce la struttura locale del progetto.

## Avvio dal codice sorgente

1. Installare Python 3.12+ e Node.js 20+.
2. Eseguire `scripts/install.ps1` su Windows oppure `scripts/install.sh` su Linux.
3. Su Windows, avviare la console con `.venv/Scripts/python.exe backend/app/main.py`.
4. Selezionare **Avvia server** e aprire dalla rete locale l'indirizzo mostrato.

Lo sviluppo del frontend usa `scripts/dev.ps1`. La compilazione locale dell'eseguibile usa `GeneraExe.py`; gli eseguibili ufficiali restano disponibili soltanto nelle Releases.

Il dialogo nativo per la destinazione viene aperto dal PC che esegue il backend. Nel container Docker, `LANDROP_DIRECTORY_ROOT` abilita il selettore web confinato: dalla dashboard si possono creare e scegliere le sottocartelle senza modificare il file YAML. Negli altri ambienti headless, la destinazione si configura tramite `LANDROP_DESTINATION` nel file `.env` locale.
