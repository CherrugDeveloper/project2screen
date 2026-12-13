# Verifica RPM, CI e README

Versione mantenuta da pyproject.toml 0.1.0; nessun tag nuovo, nessun tag spostato, nessun push o repo remoto creato. Questa fase non ha modificato extension/.

## Correzione lista vuota

`0c02b0f fix: explain empty receiver discovery in GUI` aggiunto Adw.StatusPage. Test model Python puro conferma che lista vuota mostra "Nessun ricevitore trovato, verifica che il televisore sia attivo e nella stessa rete, premi ricerca"; con ricevitori il messaggio è nascosto. Test aggiuntivo verifica che vecchia implementazione fallisse per 2 errori (AttributeError: ViewModel non ha empty_description), dopo correzione passa. Screenshot homepage README aggiornato con snapshot GTK reale.

## Output locale controllo

```text
$ .venv/bin/ruff check .
All checks passed!
```

```text
$ .venv/bin/ruff format --check .
26 files already formatted
```

```text
$ .venv/bin/pytest -q
....................................................................ssss [ 70%]
s.............................                                           [100%]
97 passed, 5 skipped in 0.07s
```

```text
$ PYTHONPATH=/usr/lib64/python3.14/site-packages .venv/bin/pytest -q
........................................................................ [ 70%]
..............................                                           [100%]
=============================== warnings summary ===============================
tests/test_gui_widgets.py::test_gui_window_can_be_created_without_host_commands
  /usr/lib64/python3.14/site-packages/gi/overrides/__init__.py:159: PyGIDeprecationWarning: GLib.unix_signal_add_full is deprecated; use GLibUnix.signal_add_full instead
  value = getattr(proxy, attr)

-- Docs: https://docs.pytest.org/en/stable/how-to/reference/warnings.html
102 passed, 1 warning in 0.21s
```

Tutti i cinque comandi hanno exit code 0. Generico venv manca GI, 5 test widget skip; caricando GI di sistema e permettendo accesso desktop tutti i test eseguiti. L'unico warning deriva da override GLib deprecato nel sistema PyGObject. Tutti i controlli privilegiati e proiezione usano mock.

`bash -n packaging/build-rpm.sh`: exit 0, nessun output.

## Controllo sintassi workflow

Actionlint non installato, usato controllo alternativo YAML. Eseguendo `/usr/bin/python3` con PyYAML `yaml.safe_load` leggo tutti `.github/workflows/*.yml` uno alla volta, output qui sotto:

```text
actionlint: not installed; using YAML syntax fallback
.github/workflows/ci.yml: YAML syntax OK
.github/workflows/release.yml: YAML syntax OK
```

exit 0. Questo non equivalente a controllo semantico GitHub Actions di actionlint. Senza repo remoto, due workflow non eseguiti su GitHub né Release create.

Configurazione CI Fedora 44, sistema GI/GTK/Adw, Xvfb e D-Bus sessione. Dipendenza workflow Release: lint/test → build RPM (con container installazione verificata) → pack zip → notes/checksums → upload artifact → verifica checksum → draft creation e allegati → infine pubblica. Se build o upload fallisce, non esegue passo pubblicazione. Zip usa direttamente `gnome-extensions pack extension/project2screen@CherrugDeveloper.github.io --out-dir dist/`, senza script build extension.

`packaging/release-notes.py` estrae solo paragrafo CHANGELOG corrispondente alla versione richiesta, fallisce mancante o vuoto; test conferma non mescola Unreleased o altre versioni.

## Build completo RPM e estensione (dopo integrazione f6aa6e6)

Installato in container Fedora 44 gnome-shell/unzip, eseguito pack istruzioni, evitando crash SIGSEGV su gnome-extensions host. release.yml chiama lo stesso build-rpm.sh, CI packaging anch'esso extension zip in container Fedora 44 senza packer host.

```bash
packaging/build-rpm.sh > /tmp/p2s-full-build.log 2>&1
```

Log completo in /tmp, non committato; qui conservo output verifica chiave. Prodotti in dist/ (ignorato git), versione 0.1.0. Nessuna modifica a extension/, nessun RPM host installato, nessun tag nuovo o push.

```text
$ rpm -qp --requires dist/project2screen-0.1.0-1.fc44.noarch.rpm
/usr/bin/python3
gnome-network-displays
gobject-introspection
gtk4
libadwaita
polkit
python(abi) = 3.14
python3-gobject
rpmlib(CompressedFileNames) <= 3.0.4-1
rpmlib(FileDigests) <= 4.6.0-1
rpmlib(PartialHardlinkSets) <= 4.0.4-1
rpmlib(PayloadFilesHavePrefix) <= 4.0-1
rpmlib(PayloadIsZstd) <= 5.4.18-1
```

```text
$ rpm -qpl dist/project2screen-0.1.0-1.fc44.noarch.rpm | rg gnome-shell/extensions
/usr/share/gnome-shell/extensions/project2screen@CherrugDeveloper.github.io
/usr/share/gnome-shell/extensions/project2screen@CherrugDeveloper.github.io/extension.js
/usr/share/gnome-shell/extensions/project2screen@CherrugDeveloper.github.io/metadata.json
```

```text
$ unzip -l dist/project2screen@CherrugDeveloper.github.io.shell-extension.zip
Archive:  dist/project2screen@CherrugDeveloper.github.io.shell-extension.zip
  Length      Date    Time    Name
  ---------  ---------- -----   ----
      309  11-03-2026 20:22   metadata.json
    10030  11-03-2026 20:22   extension.js
  ---------                     -------
    10339                     2 files
```

Build completo e container installazione verificata exit 0; test RPM %check 97 passed, 5 skipped (nessun display in container). Smoke test container Fedora 44 pulito finale:

```text
++ p2s --version
+ test 0.1.0 = 0.1.0
+ p2s --version
0.1.0
+ python3 -c 'import project2screen.gui; import project2screen.gui.app'
```

Versione CLI e GUI (inclusi Gtk/Adw) importati con successo. Due container terminati, nessun pacchetto host modificato.

## Limiti rimanenti

- Actionlint non installato, solo controllo sintassi YAML passato; nessun repo remoto, GitHub Actions/Release non eseguiti realmente.
- URL GitHub ancora placeholder specifico https://github.com/CherrugDeveloper/project2screen.
- Test container non equivale a proiezione TV reale, abilitazione quick settings o pkexec verifica hardware reale; questi rimangono da verificare dall'utente.