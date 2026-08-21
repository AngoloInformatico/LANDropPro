# LANDrop Pro

![Versione](https://img.shields.io/badge/versione-1.2.0-6858e8)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4)
![Docker](https://img.shields.io/badge/Docker-disponibile-2496ED?logo=docker&logoColor=white)
![Python](https://img.shields.io/badge/Python-%E2%89%A53.12-3776AB)
![Licenza](https://img.shields.io/badge/licenza-GPL--3.0-545b68)

**Versione attuale: 1.2.0**

LANDrop Pro è soggetto ad aggiornamenti continui per migliorarne caratteristiche, stabilità e facilità d'uso.

LANDrop Pro trasferisce file e cartelle direttamente tra dispositivi collegati alla stessa rete locale, senza account, cloud o server esterni.

## Download e distribuzione

I contenuti del progetto sono distribuiti in tre forme distinte:

| Contenuto | Posizione |
|---|---|
| Codice sorgente | directory applicative del repository GitHub |
| Eseguibile Windows `LANDropPro.exe` | sezione **[Releases](https://github.com/AngoloInformatico/LANDropPro/releases)** |
| Distribuzione Docker completa | cartella **[Docker](Docker/)** del repository |

La cartella `Docker/` è una distribuzione autonoma e distinta dal codice sorgente dell'applicazione. Contiene l'immagine precompilata `landrop-pro.tar`, il file Compose, il Dockerfile, le dipendenze e la documentazione necessaria.

## Visualizzazioni server

### Dashboard server web — tema scuro

La pagina di amministrazione consente di configurare le cartelle di ricezione e condivisione, il PIN client e gli indirizzi di rete.

![Dashboard server web di LANDrop Pro, tema scuro](Screenshot/Server-Web.png)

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
- porta automatica: se `8765` è occupata viene scelta la prima porta libera;
- selettore web Docker per creare e scegliere le cartelle di ricezione e condivisione senza modificare manualmente il file YAML;
- **disponibile come immagine Docker** per NAS, ZimaOS, CasaOS, Dockge e Docker Desktop.

## 🐳 Versione Docker

L'immagine Docker precompilata `landrop-pro.tar` (~87 MB) è inclusa nella cartella **[Docker](Docker/)** del repository. La distribuzione Docker resta separata sia dal codice sorgente dell'applicazione sia dall'eseguibile Windows pubblicato nelle Releases.

LANDrop Pro può essere eseguito su qualsiasi sistema compatibile con Docker: NAS, server Linux, ZimaOS, CasaOS, Dockge, Portainer e Docker Desktop per Windows o macOS.

La guida completa di installazione è in **[docs/docker-install.md](docs/docker-install.md)**.

### Avvio rapido Docker

```bash
# 1. Aprire la cartella Docker del repository
cd Docker

# 2. Importare l'immagine
docker load -i landrop-pro.tar

# 3. Avviare il container
docker run -d \
  --name landrop-pro \
  --restart unless-stopped \
  -p 8765:8765 \
  -e LANDROP_DIRECTORY_ROOT=/zimaos/downloads \
  -e LANDROP_DESTINATION=/zimaos/downloads/LANDrop-Ricevuti \
  -e LANDROP_DOWNLOAD_DIRECTORY=/zimaos/downloads/LANDrop-Condivisi \
  -v landrop_storage:/zimaos/downloads \
  -v landrop_data:/app/data \
  landrop-pro:latest
```

L'interfaccia web sarà disponibile su `http://<IP-DEL-SERVER>:8765`.

Le procedure per ZimaOS, Dockge e i file YAML sono disponibili in **[docs/docker-install.md](docs/docker-install.md)**.

## Requisiti

### Codice sorgente su Windows

- Windows 10 o Windows 11;
- Python 3.12 o successivo;
- Node.js 20 o successivo;
- dispositivi collegati alla stessa rete locale.

### Versione Docker

- Docker 20.10 o successivo;
- Docker Compose v2 (opzionale, per il file YAML);
- qualsiasi OS che supporti Docker (Linux, Windows, macOS, NAS).

## Avvio grafico dal codice sorgente su Windows

Il repository può essere clonato tramite il pulsante **Code** di GitHub. I comandi seguenti vanno eseguiti da PowerShell nella cartella del progetto:

```powershell
cd LANDropPro
```

Installazione dell'ambiente Python e delle dipendenze frontend:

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

Avvio della console grafica del server:

```powershell
./.venv/Scripts/python.exe ./backend/app/main.py
```

Il pulsante **Start** avvia il server. La console mostra l'indirizzo da aprire sugli altri dispositivi, ad esempio `http://192.168.1.10:8765`.

## Sviluppo frontend

Per avviare backend e server Vite in modalità sviluppo:

```powershell
./scripts/dev.ps1
```

Il frontend sarà disponibile sulla porta `5173` e inoltrerà le richieste API al backend sulla porta `8765`.

## Compilazione locale dell'eseguibile Windows

Dopo l'installazione delle dipendenze, l'eseguibile può essere compilato localmente con:

```powershell
./.venv/Scripts/python.exe ./GeneraExe.py
```

Il generatore ricostruisce il frontend e produce:

```text
dist/LANDropPro.exe
```

Gli eseguibili ufficiali sono distribuiti esclusivamente nella sezione **[Releases](https://github.com/AngoloInformatico/LANDropPro/releases)** e non fanno parte del codice sorgente del repository. I dettagli sono disponibili in [Compilazione locale dell'eseguibile Windows](docs/windows-exe.md).

## Configurazione

La configurazione di porta, destinazione, PIN e limiti di trasferimento parte dal file di esempio:

```powershell
Copy-Item .env.example .env
```

Le principali variabili disponibili sono:

- `LANDROP_PORT`;
- `LANDROP_DESTINATION`;
- `LANDROP_DOWNLOAD_DIRECTORY`;
- `LANDROP_DIRECTORY_ROOT`;
- `LANDROP_PUBLIC_URL` (opzionale, per Docker o reverse proxy);
- `LANDROP_PIN`;
- `LANDROP_REQUIRE_APPROVAL`;
- `LANDROP_MAX_CONCURRENT_TRANSFERS`;
- `LANDROP_CHUNK_SIZE`.

Password, PIN e chiavi private non devono essere inclusi nel repository.

Le impostazioni cambiate dalla dashboard server vengono conservate in `.landrop-settings.json` durante lo sviluppo e nella cartella locale dell'app quando si usa l'eseguibile. La cartella "File ricevuti dai client" è distinta da "File disponibili per i client". In Docker, entrambe possono essere create e selezionate dalla dashboard entro la radice autorizzata. Le cartelle scaricate dal client vengono preparate automaticamente come archivi ZIP.

## Test

```powershell
./scripts/test.ps1
./scripts/verify-repository.ps1
```

Documentazione aggiuntiva: [installazione](docs/installation.md), [Docker](docs/docker-install.md), [architettura](docs/architecture.md), [API](docs/api.md), [sicurezza](docs/security.md), [prestazioni](docs/performance.md) e [test](docs/testing.md).

## Licenza e copyright

Copyright 2026 Alex Lignola.

LANDrop Pro è distribuito secondo la **GNU General Public License Version 3, 29 June 2007**. Il testo completo è disponibile nel file [LICENSE](LICENSE).
