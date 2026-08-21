# Installazione Docker — LANDrop Pro

Questa guida descrive l'installazione di **LANDrop Pro** tramite Docker su ZimaOS, CasaOS, Dockge, Portainer, Docker Desktop per Windows o macOS e server Linux.

La procedura completa dedicata a ZimaOS, dalla creazione dell'immagine sul PC fino all'apertura dalla dashboard, è disponibile in **[Docker/Installazione_completa_ZimaOS.md](../Docker/Installazione_completa_ZimaOS.md)**.

La configurazione di dischi esterni e percorsi di archiviazione personalizzati è descritta in **[Docker/Configurazione_percorsi_archiviazione.md](../Docker/Configurazione_percorsi_archiviazione.md)**.

> **Immagine precompilata**: `landrop-pro.tar` (~87 MB) è incluso nella cartella **[Docker](../Docker/)** del repository insieme ai file necessari per l'installazione.

La cartella `Docker/` costituisce una distribuzione autonoma, distinta dal codice sorgente dell'applicazione. L'eseguibile Windows `LANDropPro.exe` è distribuito separatamente nella sezione **[Releases](../../releases)**.

---

## Indice

- [Requisiti](#requisiti)
- [Passo 1 — Aprire la cartella Docker e importare l'immagine](#passo-1--aprire-la-cartella-docker-e-importare-limmagine)
- [Passo 2 — Avvio rapido con `docker run`](#passo-2--avvio-rapido-con-docker-run)
- [Passo 3 — Avvio con file YAML (docker-compose)](#passo-3--avvio-con-file-yaml-docker-compose)
- [Installazione su ZimaOS / CasaOS](#installazione-su-zimaos--casaos)
- [Installazione con Dockge](#installazione-con-dockge)
- [Installazione con Portainer](#installazione-con-portainer)
- [Installazione con Docker Desktop (Windows / Mac)](#installazione-con-docker-desktop-windows--mac)
- [Variabili d'ambiente](#variabili-dambiente)
- [Gestione del container](#gestione-del-container)

---

## Requisiti

- Docker 20.10 o successivo  
- Docker Compose v2 (opzionale, solo per il file YAML)  
- Qualsiasi OS che supporti Docker: Linux, Windows, macOS, NAS

---

## Passo 1 — Aprire la cartella Docker e importare l'immagine

1. Scaricare o clonare il repository mantenendone la struttura originale.
2. Aprire la cartella `Docker/`, che contiene `landrop-pro.tar` (~87 MB).
3. Importare l'immagine nell'installazione Docker locale:

```bash
docker load -i landrop-pro.tar
```

Verifica dell'immagine importata:

```bash
docker images | grep landrop-pro
```

L'output include una riga simile alla seguente:

```
landrop-pro   latest   xxxxxxxxxxxx   ...   ~87MB
```

---

## Passo 2 — Avvio rapido con `docker run`

LANDrop Pro può essere avviato con un singolo comando:

```bash
docker run -d \
  --name landrop-pro \
  --restart unless-stopped \
  -p 8765:8765 \
  -v landrop_received:/app/received \
  -v landrop_shared:/app/shared \
  -v landrop_data:/app/data \
  landrop-pro:latest
```

L'interfaccia web è subito disponibile su:

```
http://<IP-DEL-SERVER>:8765
```

---

## Passo 3 — Avvio con file YAML (docker-compose)

È possibile creare un file `docker-compose.yaml` con il contenuto seguente oppure utilizzare `Docker/docker-compose.yaml`, già incluso nei sorgenti:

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
      - LANDROP_DESTINATION=/app/received
      - LANDROP_DOWNLOAD_DIRECTORY=/app/shared
      - LANDROP_CONFIG_FILE=/app/data/settings.json
      # Rimuovere il commento per impostare un PIN:
      # - LANDROP_PIN=1234
    volumes:
      - landrop_received:/app/received
      - landrop_shared:/app/shared
      - landrop_data:/app/data

volumes:
  landrop_received:
    driver: local
  landrop_shared:
    driver: local
  landrop_data:
    driver: local
```

Avvio del container:

```bash
docker compose -f docker-compose.yaml up -d
```

---

## Installazione su ZimaOS / CasaOS

1. Aprire la dashboard di **ZimaOS** nel browser.
2. Selezionare **App Store**, quindi **⊕ Custom Install** (o **Import**) in alto a destra.
3. Selezionare **Docker Compose** o **Import YAML**.
4. Inserire il seguente YAML nella finestra di testo:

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
      - LANDROP_DESTINATION=/app/received
      - LANDROP_DOWNLOAD_DIRECTORY=/app/shared
      - LANDROP_CONFIG_FILE=/app/data/settings.json
    volumes:
      - /DATA/AppData/LANDropPro/received:/app/received
      - /DATA/AppData/LANDropPro/shared:/app/shared
      - /DATA/AppData/LANDropPro/data:/app/data
```

> **Nota ZimaOS / NAS**: i volumi usano percorsi reali del NAS (`/DATA/AppData/...`) così i file sono accessibili direttamente dal file manager del NAS.

5. Selezionare **Submit** / **Install**.
6. Attendere l'avvio del container (LED verde).
7. Aprire `http://<IP-DEL-NAS>:8765` nel browser.

---

## Installazione con Dockge

[Dockge](https://github.com/louislam/dockge) è un'interfaccia web leggera per gestire stack Docker Compose.

1. Aprire Dockge nel browser (solitamente sulla porta `5001`).
2. Selezionare **+ New Stack**.
3. Assegnare il nome `landrop-pro`.
4. Inserire il seguente YAML nell'editor:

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
      - LANDROP_DESTINATION=/app/received
      - LANDROP_DOWNLOAD_DIRECTORY=/app/shared
      - LANDROP_CONFIG_FILE=/app/data/settings.json
      # - LANDROP_PIN=1234
    volumes:
      - landrop_received:/app/received
      - landrop_shared:/app/shared
      - landrop_data:/app/data

volumes:
  landrop_received:
  landrop_shared:
  landrop_data:
```

5. Selezionare **Deploy**.
6. Aprire `http://<IP-DEL-SERVER>:8765`.

---

## Installazione con Portainer

1. Aprire Portainer nel browser.
2. Selezionare **Stacks → + Add stack**.
3. Assegnare il nome `landrop-pro`.
4. Inserire nella sezione **Web editor** il YAML del [Passo 3](#passo-3--avvio-con-file-yaml-docker-compose).
5. Selezionare **Deploy the stack**.
6. Aprire `http://<IP-DEL-SERVER>:8765`.

---

## Installazione con Docker Desktop (Windows / Mac)

1. Avviare **Docker Desktop**.
2. Aprire il terminale (PowerShell su Windows, Terminale su macOS).
3. Dalla cartella principale del repository, aprire la directory `Docker/`:

```powershell
# Windows PowerShell
cd .\Docker
docker load -i landrop-pro.tar
```

```bash
# macOS / Linux
cd ./Docker
docker load -i landrop-pro.tar
```

4. Avviare il container:

```bash
docker run -d \
  --name landrop-pro \
  --restart unless-stopped \
  -p 8765:8765 \
  -v landrop_received:/app/received \
  -v landrop_shared:/app/shared \
  -v landrop_data:/app/data \
  landrop-pro:latest
```

5. Aprire `http://localhost:8765` nel browser.

---

## Variabili d'ambiente

Il comportamento del container può essere configurato tramite queste variabili nel file YAML o nel comando `docker run`:

| Variabile | Default nel container | Descrizione |
|---|---|---|
| `LANDROP_PORT` | `8765` | Porta di ascolto del server web |
| `LANDROP_ALLOW_REMOTE_ADMIN` | `true` | Abilita la Dashboard completa da browser remoti |
| `LANDROP_DESTINATION` | `/app/received` | Cartella interna dove salvare i file ricevuti |
| `LANDROP_DOWNLOAD_DIRECTORY` | `/app/shared` | Cartella interna dei file condivisi in rete |
| `LANDROP_PUBLIC_URL` | rilevato dal browser | URL pubblico opzionale per QR Code e collegamenti |
| `LANDROP_CONFIG_FILE` | `/app/data/settings.json` | Percorso delle preferenze salvate |
| `LANDROP_PIN` | `""` (nessun PIN) | PIN di accesso opzionale |
| `LANDROP_REQUIRE_APPROVAL` | `false` | Se `true`, richiede approvazione per ogni upload |
| `LANDROP_MAX_CONCURRENT_TRANSFERS` | `2` | Numero massimo di trasferimenti simultanei |

---

## Gestione del container

### Fermare il container

```bash
docker stop landrop-pro
```

### Riavviare il container

```bash
docker restart landrop-pro
```

### Vedere i log in tempo reale

```bash
docker logs -f landrop-pro
```

### Rimuovere il container (i dati nei volumi rimangono)

```bash
docker rm -f landrop-pro
```

### Aggiornare a una nuova versione

1. Aggiornare il repository e aprire la cartella `Docker/`, che contiene la nuova versione di `landrop-pro.tar`.
2. Importare la nuova immagine:
   ```bash
   docker load -i landrop-pro.tar
   ```
3. Ricreare il container:
   ```bash
   docker stop landrop-pro
   docker rm landrop-pro
   docker run -d --name landrop-pro --restart unless-stopped \
     -p 8765:8765 \
     -v landrop_received:/app/received \
     -v landrop_shared:/app/shared \
     -v landrop_data:/app/data \
     landrop-pro:latest
   ```
   I dati nei volumi vengono mantenuti automaticamente.

---

*LANDrop Pro — Copyright 2026 Alex Lignola — GNU GPL v3*
