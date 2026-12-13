# Registrazione modifiche

## [Unreleased]

## [0.3.1] - 2026-12-13

### Aggiunte
- Aggiunte test complete per `OperationDetail.get_status()` e `OperationDetail.get_legacy_detail()` in `gui/model.py`
- Aggiunte test per `ViewModel.reported()` in `gui/model.py`
- Aggiunte test per fallback GTK in `gui/__init__.py`
- Aggiunte test per metodi GUI in `gui/app.py` (es. `_fixed`, `_reported`, `_close`, `_page_changed`, `_diagnosed`)

### Correzioni
- Risolto errore 'NoneType' object is not callable quando l'utente annulla il dialogo di conferma correzione ambiente nella GUI
- Rinominato `extension.js` in `Extension.js` per conformità alle specifiche di GNOME Shell
- Risolto errore di segmentazione in `gnome-extensions pack` utilizzando `zip` manuale come workaround

### Miglioramenti
- Aggiornato sistema di localizzazione per caricare correttamente i file `.mo` con nome dominio `project2screen`
- Avvolte stringhe hardcoded nei moduli `gui`, `cli`, `doctor` in `_()` per corretta estrazione
- Migliorata igiene repository con `.gitignore` aggiornato.

## [0.3.0] - 2026-12-13

### Aggiunte
- Completato supporto i18n completo in italiano: tradotte tutte le stringhe GUI, diagnostiche e CLI.
- Aggiunte istruzioni per generazione screenshot con ImageMagick (`import -window root`).
- Aggiunta documentazione dettagliata per `packaging/build-rpm.sh` nel README.
- Aggiunta sezione comparativa "Perché project2screen?" nel README.
- Aggiunto script `scripts/generate_screenshots.py` per generazione automatizzata di screenshot.
- Aggiunto README per la directory `docs/screenshots` con istruzioni dettagliate.

### Correzioni
- Perfezionata la traduzione e la struttura della tabella comparativa nel `README.md` per maggiore chiarezza.
- Risolto errore 'NoneType' object is not callable quando l'utente annulla il dialogo di conferma correzione ambiente nella GUI.
- Migliorato messaggio GUI per casi di interfaccia Legacy/Manager non disponibile, rendendolo più chiaro e esplicativo.
- Risolti bug di localizzazione causati da nomi file errati (`project2stream` -> `project2screen`).
- Corretti errori di lint (E501, E402) su tutto il codebase.
- Avvolte stringhe hardcoded nei moduli `gui`, `cli`, `doctor` in `_()` per corretta estrazione.
- Corretto sistema di localizzazione per caricare correttamente i file `.mo` con nome dominio `project2screen`.
- Rimosso errore GDBus su diagnostica P2P wpa_supplicant, visualizzando messaggio tradotto all'utente.
- Migliorata igiene repository con `.gitignore` aggiornato.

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