# Verifica manuale

La verifica manuale copre i flussi su Chrome/Edge per Windows e Linux, Firefox e Safari/Chrome per Android e iOS: apertura URL e QR, file multipli, cartelle, drag & drop desktop, Unicode, file grandi, annullamento, rete Wi-Fi e cambio tema. I risultati attesi comprendono il mantenimento della struttura relativa, la gestione del conflitto `nome (1).ext` e il rifiuto di `../`.

I test automatici verificano sicurezza dei percorsi, rete, streaming, checksum, conflitti e stato delle API. Gli script di verifica sono disponibili in `scripts/`.

Per Docker vengono inoltre verificati la navigazione confinata in `LANDROP_DIRECTORY_ROOT`, il rifiuto del path traversal, la creazione delle sottocartelle e il blocco delle destinazioni esterne alla radice autorizzata.
