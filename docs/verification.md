# Verifica consegna

I comandi vengono eseguiti nella directory principale del repository.

Si è creato `.venv`, installazione con successo tramite `.venv/bin/pip install -e '.[dev]'`; il primo test in sandbox è fallito per DNS, riuscito esternamente dopo approvazione. Nessun cambiamento di sistema>sudo è stato eseguito.

## Output test automatizzati (dopo correzioni PM)

```text
$ .venv/bin/ruff check .
All checks passed!
```

```text
$ .venv/bin/ruff format --check .
14 files already formatted
```

```text
$ .venv/bin/pytest -q
........................................................                 [100%]
56 passed in 0.06s
```

I tre comandi sopra hanno tutti exit code 0. Tutti i subprocess esecuzione interattiva sono verificati con mock, senza installazioni sudo/dnf reali. L'output Fedora qui sotto conserva i risultati reali del primo recapito, questa volta non sono stati ripresi test diagnostici/proiezione in hardware reale.

## Output reale su Fedora

Sandbox ha D-Bus/netlink negati; i comandi qui sotto sono approvati eseguiti fuori sandbox.

```text
$ .venv/bin/p2s doctor
[OK] Wi-Fi P2P modes: controlli passati
[OK] NetworkManager P2P device: controlli passati
[OK] NetworkManager: controlli passati
[WARN] wpa_supplicant P2P: Error: GDBus.Error:org.freedesktop.DBus.Error.AccessDenied: Sender is not authorized to send message；accesso negato, impossibile determinare P2P capabilities
[FAIL] GNOME Network Displays: non installato
  riferimento correzione:sudo dnf install gnome-network-displays
[OK] H264 encoder: openh264enc, vah264enc
[OK] MPEG-TS mux: mpegtsmux
[OK] PipeWire source: pipewiresrc
[OK] Firewall runtime 7236/tcp: 1025-65535/tcp 1025-65535/udp
[OK] Firewall runtime 7250/tcp: 1025-65535/tcp 1025-65535/udp
[OK] Firewall permanent 7236/tcp: 1025-65535/tcp 1025-65535/udp
[OK] Firewall permanent 7250/tcp: 1025-65535/tcp 1025-65535/udp
[WARN] RTP UDP: RTP/RTCP UDP port negoziato con ricevitore; nessun port fisso da aprire. Per favore test firewall e P2P zone.
[OK] Session: wayland
[OK] ScreenCast portal: controlli passati
exit=1
```

```text
$ .venv/bin/p2s setup --dry-run
sudo dnf install gnome-network-displays
exit=0
```

## Verifica interfaccia controllo

Con `git clone --depth 1 https://github.com/GNOME/gnome-network-displays.git /tmp/p2s-upstream` si ottiene il mirror GNOME ufficiale read-only, `git rev-parse HEAD` è `da8f4de9e87c64c37cb2d70720d876c2b4045f98`. Con ricerca per GOption, application, D-Bus, port, si legge il codice sorgente:

- [app/main.c](https://github.com/GNOME/gnome-network-displays/blob/da8f4de9e87c64c37cb2d70720d876c2b4045f98/src/app/main.c): avvio generale GtkApplication, non registra opzioni CLI per selezione/avvio/stop ricevitore.
- [Manager XML](https://github.com/GNOME/gnome-network-displays/blob/da8f4de9e87c64c37cb2d70720d876c2b4045f98/src/org.gnome.NetworkDisplays.Manager.xml): Displays (aa{sv}), StartStream(UUID) → unit, StopStream(unit). Protocollo 1/2 è Miracast, 3 è Chromecast.
- [nd-manager.c](https://github.com/GNOME/gnome-network-displays/blob/da8f4de9e87c64c37cb2d70720d876c2b4045f98/src/nd-manager.c): bus session `org.gnome.NetworkDisplays.Manager`, oggetto `/org/gnome/NetworkDisplays/Manager`; unit di stream chiamato `gnome-network-displays-stream-<uuid>.service`.
- [wfd-server.c](https://github.com/GNOME/gnome-network-displays/blob/da8f4de9e87c64c37cb2d70720d876c2b4045f98/src/wfd/wfd-server.c): RTSP TCP 7236; nd-wfd-mice-provider.c è segnale TCP 7250; wfd-client.c chiama `wfd_client_rtp_ports`, RTP UDP è valore negoziato ricevitore, non porta fissa 5000/5001.

Implementazione rileva Manager con gdbus introspect, legge Displays con busctl JSON, chiama avvio/interruzione. Senza interfaccia fornisce opzioni UI chiare, con gtk-launch avvia, versioni precedenti richiedono operazioni manuali. Ricevitori non previsti non elencati versioni precedenti reali.

Locale rpm e flatpak non installati GND, impossibile test `--help` o live Manager; verificati da codice sorgente revisione fissa, flusso controllo solo mock verificato. La nuova interfaccia disponibilità su pacchetto Fedora ancora da verificare in hardware reale.

## Rischi rimanenti

- GND non installato/avviato in hardware reale, nessun test end-to-end televisore; immagine, audio, latenza, rifiuto autorizzazione e ripristino disconnessione da verificare.
- wpa_supplicant rifiuta accesso, P2P capabilities ignoto; nessuna modifica policy D-Bus con sudo.
- Firewall solo verificato zona predefinita, non rappresenta P2P o altre zone eth; UDP è risultato negoziato, deve essere testato realmente.
- Codec host non rappresenta codec sandbox Flatpak; attivazione desktop riuscita solo indica invio richiesta avvio, errori GUI successivi da verificare UI.
- Nessun aggiornamento, tag, push o release.

## Correzione PM 1: Esecuzione impostazioni interattiva

Prima si aggiunse test regressione, verifica exit code 1 su vecchia implementazione; output originale:

```text
$ .venv/bin/pytest -q tests/test_diagnostics.py -k 'setup_executes_mutations_only or setup_interactive_failure'
FF                                                                       [100%]
=================================== FAILURES ===================================
________ test_setup_executes_mutations_only_through_interactive_runner _________

    def test_setup_executes_mutations_only_through_interactive_runner():
        runner = Mock()
        runner.run.return_value = Result(0)
        runner.run_interactive.return_value = 0
        execute([["sudo", "dnf", "install", "iw"]], runner)
>       assert runner.method_calls == [("run_interactive", (["sudo", "dnf", "install", "iw"],), {})]
E       AssertionError: assert [call.run(['s...tall', 'iw'])] == [('run_interactive', (['s... 'iw'],), {})]
E       At index 0 diff: call.run(['sudo', 'dnf', 'install', 'iw']) != ('run_interactive', (['sudo', 'dnf', 'install', 'iw'],), {})
E       Use -v to get more diff

tests/test_diagnostics.py:100: AssertionError
___________ test_setup_interactive_failure_reports_exit_code_and_command _________

    def test_setup_interactive_failure_reports_exit_code_and_command():
        runner = Mock()
        runner.run.return_value = Result(0)
        runner.run_interactive.return_value = 42
>       with pytest.raises(RuntimeError, match="exit code 42.*sudo dnf install iw"):
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE RuntimeError

tests/test_diagnostics.py:107: Failed
=========================== short test summary ============================
FAILED tests/test_diagnostics.py::test_setup_executes_mutations_only_through_interactive_runner
FAILED tests/test_diagnostics.py::test_setup_interactive_failure_reports_exit_code_and_command
2 failed, 27 deselected in 0.03s
```

Controlli totali aggiornati (tutti exit code 0; subprocess tutti mock, nessuna installazione sudo):

```text
$ .venv/bin/ruff check .
All checks passed!
```

```text
$ .venv/bin/ruff format --check .
14 files already formatted
```

```text
$ .venv/bin/pytest -q
............................................                             [100%]
44 passed in 0.04s
```

## Correzione PM 2: Limite conversione errori

CLI non intercetta più KeyError/TypeError; test aggiunti confermano errori programmazione passati fuori. Manager risponde backend verifica Display container, campi necessari e tipi, JSON/KeyError/TypeError convertiti in RuntimeError con messaggi deserializzabili usando `raise ... from error` preserva cause. Response deforme e decode ricevitore hanno test. Selezione numero non numerico restituisce "inserisci numero ricevitore", non avvia proiezione. Output test completo aggiornato in cima a questo documento (56 passed).

Esecuzione terminale impostazioni, eredità stream, nessun timeout, exit code non zero, avvio senza trovare comando tutti verificati con mock; in base a specifica non modificano sistema reale. Download lunghi sudo/dnf, GND/televisore proiezione e rischi rimanenti da verificare in hardware reale.

---

# Consegna condivisa core e fase GUI

L'utente ha verificato con successo la versione CLI su hardware reale. Commit separato MIT, fine versione e API condivisa; locale `v0.1.0` annotato punta a release commit, senza push.

L'interfaccia grafica è funzionalità non ancora pubblicata, non incrementata al prossimo minor. Nessuna modifica a `extension/`. Questa fase non ha creato RPM né CI.

## Fonti valori stato e API condivisa

ReceiverService fornisce discover/start/stop/status, DiagnosticsService fornisce check/plan/execute. CLI usa anch'essa API condivisa. Operazioni sincrone fallite si propagano su, l'interfaccia grafica le mette in una singola coda di lavoro in background, con GLib.idle_add restituisce risultati e sostituisce ViewModel immutabile.

Verifica valori stato: `rg -n 'ND_SINK_STATE|0x' /tmp/p2s-upstream/src/nd-sink.h`, revision da8f4de9e87c64c37cb2d70720d876c2b4045f98 righe 36–42: DISCONNECTED=0, ENSURE_FIREWALL=0x50, WAIT_P2P=0x100, WAIT_SOCKET=0x110, WAIT_STREAMING=0x120, STREAMING=0x1000, ERROR=0x10000. stop usato insieme esplicito, status corrisponde idle/connecting/streaming/error, con ricevitore corrente allegato; stato sconosciuto segnalato errore.

## Controllo finale output

Riabilitato `.venv/bin/pip install -e '.[dev]'` con successo, aggiornati script console. Generico venv non ha system-site-packages, quindi test widget saranno skip; aggiunto GI di sistema e test con accesso desktop tutti eseguiti.

```text
$ .venv/bin/ruff check .
All checks passed!
```

```text
$ .venv/bin/ruff format --check .
22 files already formatted
```

```text
$ .venv/bin/pytest -q
..................................................................sssss. [ 74%]
.........................                                                [100%]
92 passed, 5 skipped in 0.07s
```

```text
$ PYTHONPATH=/usr/lib64/python3.14/site-packages .venv/bin/pytest -q
........................................................................ [ 74%]
.........................                                                [100%]
=============================== warnings summary ===============================
tests/test_gui_widgets.py::test_gui_window_can_be_created_without_host_commands
  /usr/lib64/python3.14/site-packages/gi/overrides/__init__.py:159: PyGIDeprecationWarning: GLib.unix_signal_add_full is deprecated; use GLibUnix.signal_add_full instead
  value = getattr(proxy, attr)

-- Docs: https://docs.pytest.org/en/stable/how-to/reference/warnings.html
97 passed, 1 warning in 0.20s
```

I quattro comandi hanno tutti exit 0. L'ultimo è stato eseguito fuori sandbox con D-Bus desktop reale; un warning deriva da override GLib deprecato nel sistema PyGObject, non dall'applicazione. Test precedenti avevano fallito per registrazione application sandbox negata, e registrazione duplicata ID application; usati test application a scope module per risolvere, questi sono i risultati dopo correzione. Impostazioni interattive, pkexec, conferma/centro e flussi falliti usano mock, senza modifiche sistema reale.

## Avvio e screenshot GUI locale

Con `/tmp/p2s-gui-capture.py` chiama `project2screen.gui.main()` (identico a p2s-gui console entry), usa Application di produzione, SystemRunner reale e desktop/D-Bus reale, senza sostituire dati ricevitore o diagnostiche. Comando:

```bash
PYTHONPATH=/usr/lib64/python3.14/site-packages .venv/bin/python /tmp/p2s-gui-capture.py
```

Metodo di acquisizione: dopo l'avvio, un timer GLib al 6° secondo usa Gtk.WidgetPaintable → Gtk.Snapshot → native Gsk renderer.render_texture → save_to_png; passa alla pagina controllo ambiente e attende 8 secondi per acquisire seconda immagine. Dopo chiusura finestra exit 0. Questo è una finestra GTK reale, non un mockup design.

- [Homepage](screenshots/gui-main.png): 760×640, Manager non disponibile, mostra messaggio chiaro e pulsante aprire GND.
- [Controllo ambiente](screenshots/gui-doctor.png): 760×640, risultati controlli reali. Questa macchina ha ora installato rpm GND, diverso dal primo recapito.

Al avvio, tema sistema emette warning per `gtk-application-prefer-dark-theme` non supportato; finestra si presenta correttamente. Nessun tema utente modificato. Nessun pkexec eseguito correzioni.

## Verifica hardware reale rimanente/limiti

- GUI scansione, proiezione, interruzione, ripristino disconnessione e autorizzazione condivisione da verificare.
- Questa macchina non ha Manager, flusso connessione stato GUI Manager è verificato con mock, schermata guida versioni precedenti è stata mostrata realmente.
- pkexec autorizzazione e installazione è verificata solo con mock, inclusi cancellazione e exit code non zero; nessuna modifica sistema.
- Operazione pulsante in background blocca, finestra sli si può cambiare tab; correzione in esecuzione blocca chiusura, evita annullamento installazione privilegiata. Homepage ogni 3 secondi verifica stato, modalità versione precedente non verifica Manager non disponibile.
- Desktop e icona solo nel repo, non installati sul sistema. Estensione Shell gestita da altro lavoratore; RPM/CI è la fase successiva.