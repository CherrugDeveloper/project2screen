# Registrazione modifiche

## [Unreleased]

### Aggiunte
- Completato supporto i18n completo in italiano: tradotte tutte le stringhe GUI, diagnostiche e CLI.
- Corretto il sistema di localizzazione per caricare correttamente i file `.mo` con nome dominio `project2screen`.
- Rimosso errore GDBus su diagnostica P2P wpa_supplicant, visualizzando messaggio tradotto all'utente.
- Migliorata igiene repository con `.gitignore` aggiornato.

### Correzioni
- Risolti bug di localizzazione causati da nomi file errati (`project2stream` -> `project2screen`).
- Corretti errori di lint (E501, E402) su tutto il codebase.
- Avvolte stringhe hardcoded nei moduli `gui`, `cli`, `doctor` in `_()` per corretta estrazione.

## [0.2.0] - 2026-11-05

- Interfaccia CLI e grafica utilizzano la stessa operazione su ricevitori, mostrando lo stato reale di proiezione.
- Aggiunta interfaccia grafica GTK in cinese, può scansionare, connettersi, interrompere, visualizzare stato e controlli ambiente.
- Correzione ambiente mostra prima i comandi, poi esegue con autorizzazione grafica; operazioni bloccanti in background.

- Pagina lista ricevitori vuota mostra messaggio "Nessun ricevitore trovato, verifica che il televisore sia attivo e nella stessa rete, premi ricerca"; con ricevitori il messaggio è nascosto.
- Schermata rapida GNOME può visualizzare ricevitori, connettersi/interrompere proiezione, e aprire interfaccia grafica.
- RPM Fedora installa una volta CLI, interfaccia grafica, icona e estensione schermata rapida; fornisce anche package zip.
- Aggiunti controlli automatici e workflow di rilascio, generano file di release solo dopo installazione in container pulito.

## 0.1.0

- Completata versione CLI per accettazione su hardware reale, fornisce diagnostiche, piani di configurazione e ingresso wireless proiezione.

- Aggiunte diagnostiche Fedora P2P, servizio, encoder, portal e firewall, con output JSON.
- Aggiunti piani di installazione/apertura firewall da confermare, dry-run e salto elementi soddisfatti.
- Aggiunto ingresso proiezione Manager GNOME Network Displays e guida UI versioni precedenti.
- Forniti collegamenti desktop, scorciatoie GNOME e checklist di accettazione hardware reale.