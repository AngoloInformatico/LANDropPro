# Installazione e aggiornamento di LANDrop Pro su ZimaOS

Questa guida descrive l'intera procedura: creazione di `landrop-pro.tar` sul PC, trasferimento dei file su ZimaOS, installazione del container e apertura di LANDrop Pro dalla dashboard.

La configurazione di esempio utilizza:

- indirizzo del server ZimaOS: `192.168.1.2`;
- porta esterna: `8766`;
- cartella dei file Docker: `/DATA/AppData/Docker`;
- cartella accessibile a LANDrop Pro: `/DATA/downloads`.

## 1. Preparazione del PC

Sono necessari:

- Windows 11 o Linux;
- Docker Desktop installato e in esecuzione;
- una copia completa e aggiornata dei sorgenti di LANDrop Pro.

Docker Desktop deve indicare che il motore Docker è pronto. La disponibilità può essere verificata con:

```bash
docker info
```

## 2. Apertura del terminale nei sorgenti

Il terminale deve essere aperto nella cartella principale `LANDropPro`, che contiene almeno:

```text
LANDropPro/
├── backend/
├── frontend/
└── Docker/
```

Su Windows 11:

1. aprire `LANDropPro` in Esplora file;
2. fare clic con il tasto destro in un punto vuoto;
3. selezionare **Apri nel Terminale**.

Su Linux, aprire `LANDropPro` nel gestore dei file e selezionare **Apri nel terminale**.

## 3. Creazione di `landrop-pro.tar`

Dal terminale aperto nella cartella principale dei sorgenti, eseguire soltanto questi due comandi:

```bash
docker build -f Docker/Dockerfile -t landrop-pro:latest .
docker save -o ./Docker/landrop-pro.tar landrop-pro:latest
```

Il primo comando crea l'immagine Docker aggiornata. Il secondo la esporta direttamente in:

```text
Docker/landrop-pro.tar
```

Prima di proseguire devono quindi essere presenti:

```text
Docker/
├── docker-compose.yaml
└── landrop-pro.tar
```

## 4. Copia dei file su ZimaOS

Aprire il file manager di ZimaOS e raggiungere:

```text
/DATA/AppData/Docker
```

Caricare o sostituire entrambi i file:

```text
landrop-pro.tar
docker-compose.yaml
```

La struttura sul server deve risultare:

```text
/DATA/AppData/Docker/
├── docker-compose.yaml
└── landrop-pro.tar
```

## 5. Apertura del terminale ZimaOS

Aprire il terminale di ZimaOS oppure collegarsi al server tramite SSH, quindi entrare nella cartella Docker:

```bash
cd /DATA/AppData/Docker
```

Verificare che entrambi i file siano presenti:

```bash
ls -lh
```

## 6. Configurazione della porta 8766

LANDrop Pro usa internamente la porta `8765`, mentre ZimaOS lo espone sulla porta esterna `8766`.

Impostare automaticamente la mappatura corretta nel file Compose:

```bash
sudo sed -i 's/"8765:8765"/"8766:8765"/' docker-compose.yaml
```

Verificare il risultato:

```bash
grep -A 2 "ports:" docker-compose.yaml
```

La configurazione deve mostrare:

```yaml
ports:
  - "8766:8765"
```

La variabile `LANDROP_PORT=8765` non deve essere modificata: `8766` è soltanto la porta usata dal browser per raggiungere il container.

## 7. Preparazione della cartella ZimaOS

Creare, se non esiste, l'unica cartella del server resa accessibile a LANDrop Pro:

```bash
sudo mkdir -p /DATA/downloads
```

Il resto del filesystem ZimaOS non viene esposto al container.

## 8. Rimozione della versione precedente

Rimuovere il container precedente:

```bash
sudo docker rm -f landrop-pro
```

Rimuovere la vecchia immagine:

```bash
sudo docker image rm landrop-pro:latest
```

Se uno dei due elementi non esiste, Docker può mostrare un messaggio `No such container` o `No such image`. In questo caso è possibile proseguire.

Non usare `docker compose down -v` e non eliminare i volumi: le impostazioni e i file presenti in `/DATA/downloads` devono rimanere disponibili.

## 9. Importazione della nuova immagine

Importare il nuovo file creato sul PC:

```bash
sudo docker load -i ./landrop-pro.tar
```

Al termine deve apparire un messaggio simile a:

```text
Loaded image: landrop-pro:latest
```

## 10. Avvio del nuovo container

Avviare LANDrop Pro con il file Compose:

```bash
sudo docker compose -f ./docker-compose.yaml up -d --force-recreate
```

Controllare lo stato:

```bash
sudo docker ps -a --filter "name=^/landrop-pro$"
```

Il container deve risultare `Up` e la colonna delle porte deve mostrare una mappatura simile a:

```text
0.0.0.0:8766->8765/tcp
```

## 11. Verifica dei log

Controllare gli ultimi messaggi dell'applicazione:

```bash
sudo docker logs --tail 100 landrop-pro
```

In assenza di errori, LANDrop Pro è pronto.

## 12. Apertura dalla dashboard ZimaOS

Aggiornare la pagina della dashboard ZimaOS e selezionare l'icona o il collegamento di LANDrop Pro.

Il collegamento deve puntare a:

```text
http://192.168.1.2:8766/
```

Lo stesso indirizzo può essere aperto direttamente in un browser collegato alla rete locale.

## 13. Scelta delle cartelle dalla dashboard LANDrop Pro

Nella sezione **Impostazioni server** sono disponibili due pulsanti **Scegli cartella**:

- **File ricevuti dai client**;
- **File disponibili per i client**.

Il selettore mostra soltanto il contenuto di `/DATA/downloads`. Da qui è possibile creare, ad esempio:

```text
/DATA/downloads/
├── LANDrop-Ricevuti/
└── LANDrop-Condivisi/
```

Le cartelle possono essere create e selezionate dall'interfaccia senza modificare nuovamente `docker-compose.yaml`.

## Risoluzione dei problemi

### Il container rimane nello stato `Created`

Visualizzare l'errore registrato da Docker:

```bash
sudo docker inspect landrop-pro --format '{{.State.Error}}'
```

Se il messaggio contiene `port is already allocated`, verificare che il file Compose utilizzi:

```yaml
ports:
  - "8766:8765"
```

Ricreare quindi il container:

```bash
cd /DATA/AppData/Docker
sudo docker rm -f landrop-pro
sudo docker compose -f ./docker-compose.yaml up -d
```

### L'icona ZimaOS non apre LANDrop Pro

Verificare la mappatura pubblicata:

```bash
sudo docker ps --filter "name=^/landrop-pro$"
```

Se il container è `Up` sulla porta `8766`, il collegamento corretto è:

```text
http://192.168.1.2:8766/
```

### Il container non compare nell'elenco

Il filtro non deve contenere un punto dopo il nome. Il comando corretto è:

```bash
sudo docker ps -a --filter name=landrop-pro
```
