# Configurazione dei percorsi di archiviazione Docker

Questa guida descrive come scegliere dove LANDrop Pro salva e condivide i file su ZimaOS, Linux e altri server Docker.

La configurazione predefinita espone al container una sola cartella del server:

```yaml
volumes:
  - /DATA/downloads:/zimaos/downloads
  - landrop_data:/app/data
```

## Come funziona il collegamento delle cartelle

Docker utilizza la sintassi:

```text
PERCORSO-SUL-SERVER:PERCORSO-NEL-CONTAINER
```

Nel collegamento seguente:

```yaml
- /DATA/downloads:/zimaos/downloads
```

- `/DATA/downloads` è la cartella fisica del server;
- `/zimaos/downloads` è il percorso utilizzato da LANDrop Pro dentro il container.

Per cambiare disco o cartella deve essere modificato soltanto il percorso a sinistra. Il percorso `/zimaos/downloads` a destra deve rimanere invariato.

## Individuazione del percorso sul server

Prima di modificare il file Compose è necessario conoscere il punto di montaggio reale del disco.

### Visualizzazione di dischi e mount point

```bash
lsblk -o NAME,LABEL,FSTYPE,SIZE,MOUNTPOINTS
```

Per cercare un disco tramite la sua etichetta, ad esempio `NAS1`:

```bash
findmnt | grep -i NAS1
```

Un risultato possibile è:

```text
/media/NAS1  /dev/sda  btrfs  rw,relatime
```

In questo esempio il percorso utilizzabile è `/media/NAS1`.

> Il nome mostrato nell'interfaccia del server non corrisponde sempre al percorso Linux. Deve essere utilizzato il mount point restituito da `lsblk` o `findmnt`.

## Creazione di una cartella dedicata

È consigliabile non esporre l'intero disco al container. Creare una directory dedicata a LANDrop Pro dentro il disco scelto.

Esempio con un disco montato in `/media/NAS1`:

```bash
sudo mkdir -p /media/NAS1/LANDropPro
```

Verificare che il disco sia montato e che la cartella esista:

```bash
findmnt /media/NAS1
ls -ld /media/NAS1/LANDropPro
```

## Modifica di `docker-compose.yaml`

Aprire la cartella che contiene i file Docker:

```bash
cd /DATA/AppData/Docker
```

Aprire `docker-compose.yaml` con un editor di testo e sostituire:

```yaml
- /DATA/downloads:/zimaos/downloads
```

con il percorso desiderato, ad esempio:

```yaml
- /media/NAS1/LANDropPro:/zimaos/downloads
```

Il blocco completo deve mantenere questa struttura e indentazione:

```yaml
services:
  landrop-pro:
    volumes:
      - /media/NAS1/LANDropPro:/zimaos/downloads
      - landrop_data:/app/data

volumes:
  landrop_data:
    driver: local
```

La modifica può essere eseguita anche dal terminale. Il comando seguente è soltanto un esempio e va adattato ai percorsi reali:

```bash
sudo sed -i 's|/DATA/downloads:/zimaos/downloads|/media/NAS1/LANDropPro:/zimaos/downloads|' docker-compose.yaml
```

## Percorsi interni da non modificare

Queste variabili devono continuare a utilizzare la radice interna `/zimaos/downloads`:

```yaml
environment:
  - LANDROP_DIRECTORY_ROOT=/zimaos/downloads
  - LANDROP_DESTINATION=/zimaos/downloads/LANDrop-Ricevuti
  - LANDROP_DOWNLOAD_DIRECTORY=/zimaos/downloads/LANDrop-Condivisi
```

La dashboard salva le scelte effettuate dall'utente come percorsi interni al container. Mantenere stabile il lato destro del volume evita di invalidare le preferenze già salvate.

## Verifica della configurazione

Prima di ricreare il container, verificare il file YAML:

```bash
sudo docker compose -f ./docker-compose.yaml config
```

Se il comando non mostra errori, applicare la nuova configurazione:

```bash
sudo docker compose -f ./docker-compose.yaml up -d --force-recreate
```

Controllare lo stato e gli ultimi log:

```bash
sudo docker ps --filter "name=^/landrop-pro$"
sudo docker logs --tail 100 landrop-pro
```

## Scelta delle sottocartelle dalla dashboard

Dopo il riavvio, i pulsanti **Scegli cartella** della dashboard LANDrop Pro consentono di creare e selezionare le sottocartelle contenute nella directory autorizzata.

Esempio sul server:

```text
/media/NAS1/LANDropPro/
├── LANDrop-Ricevuti/
└── LANDrop-Condivisi/
```

I percorsi visualizzati dalla dashboard saranno invece:

```text
/zimaos/downloads/LANDrop-Ricevuti
/zimaos/downloads/LANDrop-Condivisi
```

Questa differenza è normale: i primi sono percorsi fisici del server, mentre i secondi sono percorsi interni al container.

## Altri esempi

### Cartella interna di ZimaOS

```yaml
- /DATA/downloads:/zimaos/downloads
```

### Disco esterno denominato `ARCHIVIO`

```yaml
- /media/ARCHIVIO/LANDropPro:/zimaos/downloads
```

### Cartella di un server Linux

```yaml
- /srv/landrop:/zimaos/downloads
```

### Percorso contenente spazi

Racchiudere l'intera associazione tra virgolette:

```yaml
- "/media/Archivio File/LANDropPro:/zimaos/downloads"
```

## Cambio di percorso con file già presenti

Prima di cambiare percorso è consigliabile arrestare il container:

```bash
sudo docker stop landrop-pro
```

Copiare i dati dalla vecchia directory a quella nuova, quindi applicare il nuovo file Compose:

```bash
sudo cp -a /vecchio/percorso/. /nuovo/percorso/
sudo docker compose -f ./docker-compose.yaml up -d --force-recreate
```

Prima della copia, sostituire i percorsi di esempio con quelli reali e verificarli attentamente.

## Avvertenze per dischi esterni

- Il disco deve essere montato prima dell'avvio del container.
- Il mount point deve essere stabile anche dopo il riavvio del server.
- LANDrop Pro deve avere accesso in lettura e scrittura alla cartella scelta.
- Non deve essere esposta l'intera radice del server, ad esempio `/` o `/DATA`, quando è sufficiente una cartella dedicata.
- Se il disco viene scollegato, arrestare LANDrop Pro per evitare che i file vengano scritti in una posizione diversa da quella prevista.

Per tornare alla configurazione predefinita, ripristinare:

```yaml
- /DATA/downloads:/zimaos/downloads
```
