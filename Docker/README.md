# Docker — LANDrop Pro

Questa cartella contiene i file per la containerizzazione di **LANDrop Pro**.

> La guida completa per ZimaOS, Dockge, Portainer e Docker Desktop è disponibile in **[docs/docker-install.md](../docs/docker-install.md)**.

> La procedura completa, dalla creazione di `landrop-pro.tar` all'apertura dalla dashboard ZimaOS, è disponibile in **[Installazione_completa_ZimaOS.md](Installazione_completa_ZimaOS.md)**.

> La configurazione di dischi interni, unità esterne e percorsi personalizzati è descritta in **[Configurazione_percorsi_archiviazione.md](Configurazione_percorsi_archiviazione.md)**.

---

## 📁 Contenuto della cartella

```text
Docker/
├── Dockerfile             # Multi-stage Dockerfile (Frontend Node.js + Backend Python)
├── Crea_landrop-pro.tar.md # Guida alla creazione locale dell'immagine esportata
├── Configurazione_percorsi_archiviazione.md # Percorsi e dischi personalizzati
├── Installazione_completa_ZimaOS.md # Procedura completa per ZimaOS
├── docker-compose.yaml    # Configurazione Docker Compose (da usare con l'immagine .tar)
├── landrop-pro.tar        # Immagine Docker precompilata
├── requirements.txt       # Dipendenze Python backend
├── .dockerignore          # Esclusione file temporanei dalla build
└── README.md              # Questa guida
```

> `landrop-pro.tar` (~87 MB) è incluso nella cartella `Docker/` insieme a tutti i file necessari per l'esecuzione tramite container.

La distribuzione Docker è autonoma e distinta dal codice sorgente dell'applicazione. L'eseguibile Windows `LANDropPro.exe` è pubblicato separatamente nella sezione **[Releases](../../releases)**.

---

## 🚀 Avvio rapido

### 1. Importa l'immagine

Dalla cartella `Docker/`, l'immagine inclusa può essere importata con:

```bash
docker load -i landrop-pro.tar
```

### 2. Avvia con docker-compose

Dalla cartella `Docker/`:

```bash
docker compose -f docker-compose.yaml up -d
```

L'app sarà disponibile su `http://<IP-DEL-SERVER>:8765`.

---

## 🧊 Avvio rapido YAML per ZimaOS / CasaOS / Dockge

Il seguente YAML può essere importato nell'interfaccia del sistema Docker:

```yaml
name: landrop-pro

services:
  landrop-pro:
    image: landrop-pro:latest
    container_name: landrop-pro
    restart: unless-stopped
    ports:
      - "8765:8765"
    environment:
      - LANDROP_PORT=8765
      - LANDROP_ALLOW_REMOTE_ADMIN=true
      - LANDROP_DIRECTORY_ROOT=/zimaos/downloads
      - LANDROP_DESTINATION=/zimaos/downloads/LANDrop-Ricevuti
      - LANDROP_DOWNLOAD_DIRECTORY=/zimaos/downloads/LANDrop-Condivisi
      - LANDROP_CONFIG_FILE=/app/data/settings.json
      # - LANDROP_PIN=1234
    volumes:
      - /DATA/downloads:/zimaos/downloads
      - landrop_data:/app/data

volumes:
  landrop_data:
```

Il mount espone al container soltanto `/DATA/downloads`. Dalla dashboard LANDrop Pro è quindi possibile creare e scegliere le sottocartelle per i file ricevuti e per quelli disponibili, senza modificare il YAML e senza mostrare il resto del server.

---

## ⚙️ Variabili d'ambiente disponibili

| Variabile | Default | Descrizione |
|---|---|---|
| `LANDROP_PORT` | `8765` | Porta di ascolto del server web |
| `LANDROP_ALLOW_REMOTE_ADMIN` | `true` | Dashboard completa per browser remoti |
| `LANDROP_DIRECTORY_ROOT` | `/zimaos/downloads` | Radice visibile nel selettore web |
| `LANDROP_DESTINATION` | `/zimaos/downloads/LANDrop-Ricevuti` | Cartella dove salvare i file ricevuti |
| `LANDROP_DOWNLOAD_DIRECTORY` | `/zimaos/downloads/LANDrop-Condivisi` | Cartella dei file condivisi in rete |
| `LANDROP_PUBLIC_URL` | rilevato dal browser | URL pubblico opzionale per QR Code e collegamenti |
| `LANDROP_CONFIG_FILE` | `/app/data/settings.json` | Percorso preferenze |
| `LANDROP_PIN` | `""` | PIN opzionale di protezione |
| `LANDROP_REQUIRE_APPROVAL` | `false` | Approvazione manuale degli upload |

---

## 🛑 Gestione del container

```bash
# Fermare
docker compose -f docker-compose.yaml down

# Log in tempo reale
docker compose -f docker-compose.yaml logs -f

# Riavviare
docker compose -f docker-compose.yaml restart
```

---

## 🔨 Build dell'immagine da sorgenti (opzionale)

La procedura completa è disponibile in **[Crea_landrop-pro.tar.md](Crea_landrop-pro.tar.md)**.

La ricompilazione locale e l'esportazione dell'immagine usano i due comandi seguenti:

```bash
# dalla cartella principale del repository (LANDropPro/)
docker build -f Docker/Dockerfile -t landrop-pro:latest .
docker save -o ./Docker/landrop-pro.tar landrop-pro:latest
```

---

*LANDrop Pro — Copyright 2026 Alex Lignola — GNU GPL v3*
