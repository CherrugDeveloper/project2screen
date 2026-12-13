# Registrazione modifiche

## [Unreleased]

### Aggiunte
- Screenshot GUI italiani in `docs/screenshots/gui-main-italian.png` e `docs/screenshots/gui-doctor-italian.png`
- Supporto internazionalizzazione (i18n) completo per l'interfaccia utente in italiano
- File di traduzione gettext (`locale/it/LC_MESSAGES/project2stream.mo`) per messaggi CLI, GUI, diagnostici, backend e documentazione
- Aggiornamento del packaging RPM per includere correttamente i file di traduzione in `/usr/share/locale`

### Correzioni
- Aggiornamento del percorso di ricerca dei file locale in `src/project2screen/__init__.py` per supportare installazione RPM con traduzioni in `/usr/share/locale`
- Modifica del file spec RPM per includere la directory `%{_datadir}/locale/it/LC_MESSAGES/` nella sezione `%files`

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