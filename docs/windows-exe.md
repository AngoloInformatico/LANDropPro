# Creazione EXE Windows

`GeneraExe.py` è il generatore riutilizzabile dell'eseguibile standalone.

## Procedura

Da PowerShell, nella cartella principale del progetto:

```powershell
./.venv/Scripts/python.exe ./GeneraExe.py
```

Lo script esegue automaticamente queste operazioni:

1. installa le dipendenze npm se `frontend/node_modules` non esiste;
2. ricostruisce React/Vite in `frontend/dist`;
3. installa PyInstaller nel virtualenv se manca;
4. raccoglie backend, Tkinter, Uvicorn, system tray, icona e frontend;
5. aggiorna `dist/LANDropPro.exe`.

Spec, cache e build intermedie sono conservate in `build/pyinstaller`. La cartella `dist/` contiene soltanto l'artefatto distribuibile: può essere pubblicato nel repository o allegato a una GitHub Release.

L'eseguibile apre la console grafica senza finestra terminale. Da qui è possibile avviare o arrestare il server, aprire il browser e copiare l'URL LAN. Porta e destinazione si modificano dal pannello Impostazioni; se la porta è occupata viene scelta automaticamente la prima libera. La chiusura o la minimizzazione sposta LANDrop Pro nell'area di notifica.
