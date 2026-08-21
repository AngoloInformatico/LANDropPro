# API

La documentazione interattiva è disponibile su `/docs`.

- `GET /api/status` — stato, destinazione, spazio libero e IP LAN.
- `GET /api/network` — interfacce IPv4.
- `GET /api/qr?url=...` — QR code PNG in data URL.
- `POST /api/auth/verify` — verifica PIN e apre una sessione temporanea HttpOnly.
- `POST /api/config/destination` e `/choose` — destinazione manuale o dialogo nativo.
- `POST /api/config/download-directory/choose` — cartella esposta ai client per i download.
- `GET /api/config/directories?path=...` — elenca le sottocartelle della radice Docker autorizzata.
- `POST /api/config/directories` — crea una sottocartella nella radice Docker autorizzata.
- `POST /api/config/pin` — attiva, cambia o disattiva il PIN (solo PC server).
- `GET /api/files?path=...` — elenca una cartella condivisa.
- `GET /api/files/download?path=...` — scarica un file o una cartella come ZIP.
- `POST /api/transfers` — crea sessione con `total_bytes` e `total_files`.
- `POST /api/transfers/{id}/upload` — multipart `upload`, `relative_path`, `mode`.
- `POST /api/transfers/{id}/complete` — chiusura.
- `DELETE /api/transfers/{id}` — annullamento.
- `WS /api/ws/{id}` — eventi di avanzamento JSON.
