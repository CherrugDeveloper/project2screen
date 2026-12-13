# Screenshot Documentation

Questi screenshot mostrano l'interfaccia utente italiana di project2screen.

> **Nota**: Gli screenshot sono aggiornati a giugno 2024. Per rigenerarli in un ambiente grafico, segui le istruzioni.

## Generazione automatica

```bash
Xvfb :99 -screen 0 1200x800x24 &
export DISPLAY=:99
python3 scripts/generate_screenshots.py
```

## Generazione manuale con ImageMagick (consigliato per ambienti headless)

```bash
# 1. Avvia Xvfb
Xvfb :99 -screen 0 1200x800x24 &
export DISPLAY=:99

# 2. Compila le traduzioni italiane
msgfmt -o src/project2screen/locale/it/LC_MESSAGES/project2screen.mo locale/it/LC_MESSAGES/project2screen.po

# 3. Avvia l'applicazione
p2s-gui &

# 4. Cattura le schermate con ImageMagick
import -window root docs/screenshots/gui-main-italian.png
# (passa alla scheda "Environment Check" spuntando il pulsante "Re-check")
import -window root docs/screenshots/gui-doctor-italian.png

# 5. Ferma l'applicazione
pkill -f p2s-gui
```

## Generazione manuale con gnome-screenshot

Se `gnome-screenshot` è disponibile:

```bash
p2s-gui
# Cattura le schermate in un altro terminale:
gnome-screenshot -w -f docs/screenshots/gui-main-italian.png
# (passa alla scheda "Environment Check" e poi:)
gnome-screenshot -w -f docs/screenshots/gui-doctor-italian.png
```

## Contenuto delle schermate

- **gui-main-italian.png**: Schermata principale con lista ricevitori
- **gui-doctor-italian.png**: Pagina di diagnostica ambiente (Environment Check)
