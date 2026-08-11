# LANDrop Pro

![Versione](https://img.shields.io/badge/versione-1.1.0-6858e8)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4)
![Python](https://img.shields.io/badge/Python-%E2%89%A53.12-3776AB)
![Licenza](https://img.shields.io/badge/licenza-GPL--3.0-545b68)

**Versione attuale: 1.1.0 — Created by Alex Lignola**

LANDrop Pro è soggetto ad aggiornamenti continui per migliorarne caratteristiche, stabilità e facilità d'uso.

LANDrop Pro trasferisce file e cartelle direttamente tra dispositivi collegati alla stessa rete locale, senza account, cloud o server esterni.

## Visualizzazioni server

### Dashboard server web — tema chiaro

La pagina di amministrazione consente di configurare le cartelle di ricezione e condivisione, il PIN client e gli indirizzi di rete.

![Dashboard server web di LANDrop Pro, tema chiaro](Screenshot/Server-Web.png)

### Console server Python — Windows

La console desktop controlla avvio e arresto del server, URL locale, porta e accesso alle impostazioni.

<p align="center">
  <img src="Screenshot/Server-Python.png" alt="Console server Python di LANDrop Pro su Windows" width="656">
</p>

## Visualizzazioni della pagina client

### Visualizzazione smartphone — tema chiaro

Interfaccia mobile centrata, ottimizzata per l'invio e la ricezione tramite touchscreen.

<p align="center">
  <img src="Screenshot/Client-Mobile.png" alt="Pagina client di LANDrop Pro su smartphone, tema chiaro" width="400">
</p>

### Visualizzazione PC portatile Windows — tema chiaro

Interfaccia desktop orizzontale con selezione file, trascinamento e comandi bidirezionali affiancati.

![Pagina client di LANDrop Pro su PC portatile Windows, tema chiaro](Screenshot/Client-Windows-Laptop.png)

## Caratteristiche principali

- trasferimento di file multipli e cartelle con struttura relativa;
- trasferimento bidirezionale: i client possono sfogliare e scaricare file o cartelle condivisi dal server;
- upload streaming a blocchi, adatto anche a file di grandi dimensioni;
- avanzamento, velocità, annullamento e checksum SHA-256;
- rilevamento degli indirizzi LAN e collegamento tramite QR Code;
- risoluzione dei conflitti con rinomina automatica;
- PIN configurabile dalla dashboard, sessioni temporanee e protezione contro path traversal;
- console desktop compatta con Start, Stop, LED di stato e system tray;
- dashboard automatica sul PC server e pagina di invio semplificata sui dispositivi client;
- interfaccia responsive con tema chiaro e scuro;
- porta automatica: se `8765` è occupata viene scelta la prima porta libera.

## Requisiti

- Windows 10 o Windows 11;
- Python 3.12 o successivo;
- Node.js 20 o successivo;
- dispositivi collegati alla stessa rete locale.

## Avvio grafico da sorgenti su Windows

Clona il repository tramite il pulsante **Code** di GitHub, quindi apri PowerShell nella cartella del progetto:

```powershell
cd LANDropPro
```

Installa l'ambiente Python e le dipendenze frontend:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
./scripts/install.ps1
```

Costruisci l'interfaccia web:

```powershell
cd frontend
npm run build
cd ..
```

Avvia la console grafica del server:

```powershell
./.venv/Scripts/python.exe ./backend/app/main.py
```

Premi **Start** nella console. L'indirizzo da aprire sugli altri dispositivi verrà mostrato nella finestra, ad esempio `http://192.168.1.10:8765`.

## Sviluppo frontend

Per avviare backend e server Vite in modalità sviluppo:

```powershell
./scripts/dev.ps1
```

Il frontend sarà disponibile sulla porta `5173` e inoltrerà le richieste API al backend sulla porta `8765`.

## Creazione dell'eseguibile Windows

Dopo aver installato le dipendenze, esegui:

```powershell
./.venv/Scripts/python.exe ./GeneraExe.py
```

Il generatore ricostruisce il frontend e crea:

```text
dist/LANDropPro.exe
```

Puoi rieseguire `GeneraExe.py` dopo ogni aggiornamento del progetto. I dettagli sono disponibili in [Creazione EXE Windows](docs/windows-exe.md).

## Avanzamento della versione

Ogni aggiornamento destinato a una nuova release deve aumentare la versione semantica prima della build:

```powershell
./scripts/bump-version.ps1 -Version 1.1.1
```

Lo script aggiorna `VERSION`, backend, frontend, package lock, metadati Windows e README. `scripts/verify-repository.ps1` e i test impediscono una release quando le versioni non sono allineate.

## Configurazione

Per personalizzare porta, destinazione, PIN e limiti di trasferimento, copia il file di esempio:

```powershell
Copy-Item .env.example .env
```

Le principali variabili disponibili sono:

- `LANDROP_PORT`;
- `LANDROP_DESTINATION`;
- `LANDROP_DOWNLOAD_DIRECTORY`;
- `LANDROP_PIN`;
- `LANDROP_REQUIRE_APPROVAL`;
- `LANDROP_MAX_CONCURRENT_TRANSFERS`;
- `LANDROP_CHUNK_SIZE`.

Non inserire password, PIN o chiavi private nel repository.

Le impostazioni cambiate dalla dashboard server vengono conservate in `.landrop-settings.json` durante lo sviluppo e nella cartella locale dell'app quando si usa l'eseguibile. La cartella “File ricevuti dai client” è distinta da “File disponibili per i client”. Le cartelle scaricate dal client vengono preparate automaticamente come archivi ZIP.

## Test

```powershell
./scripts/test.ps1
./scripts/verify-repository.ps1
```

Documentazione aggiuntiva: [installazione](docs/installation.md), [architettura](docs/architecture.md), [API](docs/api.md), [sicurezza](docs/security.md), [prestazioni](docs/performance.md) e [test](docs/testing.md).

## Licenza e autore

Copyright 2026 Alex Lignola — [Angolo Informatico](https://www.youtube.com/@AngoloInformatico).

LANDrop Pro è distribuito secondo la **GNU General Public License Version 3, 29 June 2007**. Consulta il file [LICENSE](LICENSE).
