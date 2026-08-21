# Creazione locale di `landrop-pro.tar`

Questa procedura crea l'immagine Docker precompilata di LANDrop Pro e la salva nel file `Docker/landrop-pro.tar`.

## Requisiti

La procedura richiede:

- un PC con Windows 11 o Linux;
- Docker Desktop installato;
- una copia completa dei sorgenti di LANDrop Pro già estratta sul PC.

## 1. Avviare Docker Desktop

Aprire **Docker Desktop** dal menu Start di Windows 11 o dal menu delle applicazioni di Linux.

Attendere che Docker Desktop indichi che il motore Docker è in esecuzione. Il primo avvio può richiedere alcuni minuti.

Per verificare il funzionamento, aprire un terminale e digitare:

```bash
docker info
```

Se il comando mostra le informazioni del sistema Docker, il programma è pronto. Se compare un messaggio simile a `Cannot connect to the Docker daemon`, Docker Desktop non è ancora avviato o non ha terminato il caricamento.

## 2. Individuare la cartella principale dei sorgenti

La cartella corretta è quella principale di LANDrop Pro. Al suo interno devono essere visibili almeno queste directory:

```text
LANDropPro/
├── backend/
├── frontend/
└── Docker/
```

I comandi di creazione non devono essere avviati dall'interno della cartella `Docker/`, ma dalla cartella superiore `LANDropPro/`.

## 3. Aprire il terminale nella cartella corretta

### Windows 11

1. Aprire la cartella principale `LANDropPro` in Esplora file.
2. Fare clic con il tasto destro in un punto vuoto della cartella.
3. Selezionare **Apri nel Terminale**.
4. Verificare che il percorso mostrato dal terminale termini con `LANDropPro`.

In alternativa, fare clic sulla barra degli indirizzi di Esplora file, digitare `powershell` e premere Invio.

### Linux

1. Aprire la cartella principale `LANDropPro` nel gestore dei file.
2. Fare clic con il tasto destro in un punto vuoto della cartella.
3. Selezionare **Apri nel terminale**.

Se questa voce non è disponibile, aprire un terminale e raggiungere manualmente la cartella con:

```bash
cd /percorso/della/cartella/LANDropPro
```

## 4. Verificare il contenuto della cartella

Nel terminale eseguire uno dei comandi seguenti:

```powershell
# Windows 11
dir
```

```bash
# Linux
ls
```

Nell'elenco devono comparire le cartelle `backend`, `frontend` e `Docker`. Se non compaiono, il terminale è stato aperto nel percorso sbagliato.

## 5. Creare `landrop-pro.tar`

I comandi di controllo mostrati nelle sezioni precedenti sono facoltativi. Per creare `landrop-pro.tar` devono essere eseguiti soltanto i due comandi seguenti, nello stesso ordine. I comandi sono identici su PowerShell per Windows 11 e su un terminale Linux.

```bash
docker build -f Docker/Dockerfile -t landrop-pro:latest .
docker save -o ./Docker/landrop-pro.tar landrop-pro:latest
```

Il primo comando costruisce l'immagine locale `landrop-pro:latest` usando `Docker/Dockerfile`.

Il secondo comando esporta l'immagine e crea o sostituisce il file:

```text
Docker/landrop-pro.tar
```

Al termine, il file rimane nella cartella `Docker/`, separato dal codice sorgente dell'applicazione. Per la creazione di `landrop-pro.tar` non sono necessari altri comandi.
