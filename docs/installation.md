# Installazione

1. Installa Python 3.12+ e Node.js 20+.
2. Esegui `scripts/install.ps1` su Windows oppure `scripts/install.sh` su Linux.
3. Su Windows avvia la console con `.venv/Scripts/python.exe backend/app/main.py`.
4. Premi **Avvia server** e apri l'indirizzo indicato dalla rete locale.

Per lavorare sul frontend usa `scripts/dev.ps1`. Per creare l'eseguibile usa `GeneraExe.py`.

Il dialogo nativo per la destinazione viene aperto dal PC che esegue il backend. In un ambiente headless configura `LANDROP_DESTINATION` nel file `.env` locale.
