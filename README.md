# Project2Screen

![Version](https://img.shields.io/badge/version-0.3.0-blue)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Diagnostic e lanciatore wireless per display su Fedora**. `p2s` utilizza i receiver Miracast/Chromecast di GNOME Network Displays senza implementare direttamente i protocolli. Richiede Python 3.12 o superiore, una sessione desktop e un ricevitore compatibile.

## **Perché project2screen?**

| Funzionalità | GNOME Network Displays | project2screen |
|----------------|------------------------|----------------|
| **Interfaccia principale** | App dedicata a schermo intero | Launcher integrato GNOME con icona nella barra delle applicazioni |
| **Diagnostica ambiente** | Richiede comandi manuali | Dashboard con correzioni automatiche |
| **Configurazione** | Manuale | Wizard guidato con piani di correzione |
| **CLI** | Non disponibile | Strumento completo da terminale |
| **Estensione Shell** | Nessuna | Pulsante Schermo proiettore nelle impostazioni rapide |
| **Audio** | Configurazione complessa | Gestione automatica con negoziazione porte |
| **Firewall** | Configurazione manuale richiesta | Correzione automatica con negoziazione porte UDP |

## **Installazione e test rapido (RPM locale)**

Nella directory del progetto esegui i seguenti comandi:

1. Se hai installato con pip in precedenza, rimuovi prima per evitare che versioni precedenti in `~/.local/bin` vengano eseguite:

   ```bash
   pip uninstall -y project2screen
   ```

2. L'RPM costruito con `packaging/build-rpm.sh` sarà in `dist/project2screen-<versione>-1.fc45.noarch.rpm`. Installalo:

   ```bash
   sudo dnf install ./dist/project2screen-*.noarch.rpm
   ```

3. Verifica la versione e controlla l'ambiente, risolvendo eventuali FAIL come indicato da doctor:

   ```bash
   p2s --version
   p2s doctor
   ```

4. **Accendi prima la modalità specchio proiezione/schermo sul televisore**, quindi esegui il comando seguente, oppure apri "Project2Screen" dal menu applicazioni:

   ```bash
   p2s-gui
   ```

   Premi su ricerca, seleziona il televisore e connettiti; accetta la condivisione dello schermo e l'autorizzazione del televisore.

5. **Installazione dell'estensione Shell**:
   Per istruzioni dettagliate, troubleshooting e installazione manuale, vedi `extension/README.md`.
   Per un'installazione rapida dalla directory `extension/`:

   ```bash
   cd extension
   make install
   gnome-extensions enable project2screen@CherrugDeveloper.github.io
   ```

   Poi **esci e riloggi**. Nella schermata rapida (il menu con Wi-Fi/Bluetooth) apparirà il pulsante "Schermo proiettore". Se non trovi il pulsante, verifica con:

   ```bash
   gnome-extensions info project2screen@CherrugDeveloper.github.io
   journalctl --user -b | grep -i project2screen
   ```

Per rimuovere:

```bash
sudo dnf remove project2screen
```

### Checklist di accettazione su hardware reale

- [ ] Versione corretta, FAIL di doctor risolti.
- [ ] GUI riesce a scansionare il televisore, autorizzazione riuscita proiezione, immagine, audio e latenza accettabili.
- [ ] Schermata rapida riesce a selezionare il televisore e proiettare, icona schermo nella barra delle applicazioni.
- [ ] GUI e schermata rapida riescono a fermare, stato e icona ripristinati.
- [ ] Rifiuto autorizzazione, disconnessione riescono a riscansionare e riconnettersi.
- [ ] Correzione un-click dell'ambiente elenca i comandi, confermati, quindi esegue con pkexec autorizzazione.
- [ ] Dopo l'installazione RPM, CLI, GUI, menu applicazioni e estensione sono tutti funzionanti.

## GUI e CLI

![Schermata principale proiezione (italiano)](docs/screenshots/gui-main-italian.png)
![Controllo ambiente (italiano)](docs/screenshots/gui-doctor-italian.png)

La GUI offre scansione, connessione, interruzione e visualizzazione stato. La pagina controllo ambiente mostra un piano di correzione un-click che mostra i comandi prima di richiedere l'autorizzazione admin; le operazioni bloccanti vengono eseguite in background.

```bash
p2s doctor
p2s doctor --json
p2s setup --dry-run
p2s setup
p2s cast
p2s cast --stop
```

## Installazione da GitHub Releases

Scarica l'RPM Fedora 45 da [GitHub Releases](https://github.com/CherrugDeveloper/project2screen/releases/latest). Esegui il comando seguente nella directory di download:

```bash
sudo dnf install ./project2screen-*.rpm
```

Successivamente, segui i passaggi precedenti per verificare l'ambiente e abilitare l'estensione. In alternativa, puoi installare il pacchetto zip indipendentemente, quindi abilita l'estensione e riavvia la sessione:

```bash
gnome-extensions install --force project2screen@CherrugDeveloper.github.io.shell-extension.zip
```

I risultati di doctor riportano OK/WARN/FAIL; FAIL restituisce 1; AccessDenied indica impossibilità di determinare lo stato. Il dry-run di setup elenca solo il piano; l'esecuzione reale richiede input `y` dopo aver inserito `sudo`, interrompe in caso di errore, potrebbe aver completato parzialmente i cambiamenti. Le correzioni del firewall agiscono sulla zona predefinita, UDP port è negoziato con ricevitore, non apertura generica.

Cast elenca i ricevitori disponibili per selezione; avvio non garantisce schermata attiva, richiede comunque autorizzazione portal e televisore. Se il Manager di GNOME Network Displays non è disponibile, apri la finestra GNOME Network Displays, scansiona, scegli e avvia l'interruzione della proiezione. Vedi [verifica interfaccia controllo](docs/verification.md).

## Scorciatoie GNOME

L'RPM fornisce l'ingresso GUI; necessario solo da sorgente installazione:

```bash
mkdir -p ~/.local/share/applications
cp data/io.github.CherrugDeveloper.Project2Screen.desktop ~/.local/share/applications/
```

Aggiungi Super+K, mantenendo eventuali scorciatoie esistenti; usa percorsi assoluti per evitare differenze PATH di GNOME:

```bash
p2s_path="$(command -v p2s-gui)"
test -n "$p2s_path" || exit 1
shortcut=/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/project2screen/
existing="$(gsettings get org.gnome.settings-daemon.plugins.media-keys custom-keybindings)"
python3 - "$existing" "$shortcut" <<'PY'
import ast
import subprocess
import sys
value = sys.argv[1].removeprefix('@as ')
paths = ast.literal_eval(value)
if sys.argv[2] not in paths:
    paths.append(sys.argv[2])
subprocess.run(['gsettings', 'set', 'org.gnome.settings-daemon.plugins.media-keys',
                'custom-keybindings', repr(paths)], check=True)
PY
gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$shortcut name 'Project2Screen'
gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$shortcut command "$p2s_path"
gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$shortcut binding '<Super>k'
```

Per conflitti di scorciatoie, modifica in "Impostazioni → Tastiera → Scorciatoie personalizzate".

## Sviluppatori

### Installazione e test da sorgente

Prima installa le dipendenze di sistema, e abilita venv a leggere GI:

```bash
sudo dnf install python3-gobject gobject-introspection gtk4 libadwaita gnome-network-displays
python3 -m venv --system-site-packages .venv
```

```bash
source .venv/bin/activate
pip install -e '.[dev]'
ruff check .
ruff format --check .
pytest -q
```

I test usano runner/backend iniettati, senza modifiche privilegiate host; widget test mancanti GI o display si saltano automaticamente. Solo CLI disponibile con `pip install --user .` o `pipx install .`, assicurandosi che `~/.local/bin` sia nel PATH.

### API condivise

`ReceiverService(backend)` fornisce `discover/start/stop/status`; `ReceiverStatus` è uno stato immutabile con il ricevitore corrente, diretto dallo stato Manager senza ipotizzare successo avvio. `DiagnosticsService(runner)` fornisce `check/plan/execute`. Queste API sono operazioni sincrone, l'interfaccia grafica deve eseguirle in background; back-end non disponibile e operazioni fallite si propagano su.

### Build e CI

Il progetto utilizza `packaging/build-rpm.sh` per la creazione automatizzata degli RPM.

#### Build RPM

```bash
# Build standard
./packaging/build-rpm.sh

# Build senza integrazione estensione (fase di sviluppo)
./packaging/build-rpm.sh --without-extension
```

Il processo richiede Podman rootless configurato, Python 3 e tar. Lo script:
1. Crea un archivio sorgente.
2. Costruisce l'RPM in un container Fedora 45 isolato.
3. Esegue test di integrazione in un container pulito per verificare che tutte le dipendenze siano correttamente dichiarate nell'RPM.

I prodotti finali vengono generati nella directory `dist/`.

#### CI e Workflow

Le pipeline CI automatizzano:
- Linting (`ruff`) e test unitari/integrazione (`pytest` con backend iniettati).
- Test dell'interfaccia GUI sotto Xvfb.
- Il workflow di rilascio verifica tag/versione, rigenera build e zip, ed effettua installazioni di verifica in container puliti prima di pubblicare su GitHub.

---

## Traduzione

Questo progetto utilizza il sistema di internazionalizzazione gettext con file .po/.mo per supportare traduzioni multiple. L'italiano è la lingua predefinita. Per aggiungere nuove traduzioni:

```bash
# Genera file .pot (template) di base
pybabel extract -k _ -k _lazy -o locale/project2screen.pot .

# Genera file .po per nuova lingua (es. francese)
msginit --input=locale/project2screen.pot --locale=fr --output=locale/fr/LC_MESSAGES/project2screen.po

# Aggiorna file .po esistenti
pybabel update -i locale/project2screen.pot -d locale -l it

# Compila file .po in .mo
pybabel compile -d locale -l it
```