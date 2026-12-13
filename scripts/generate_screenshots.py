"""Generate screenshots for documentation from GUI application.

This script requires a graphical environment or Xvfb to be running.
Usage:
    1. Install Xvfb: sudo dnf install xorg-x11-server-Xvfb gnome-screenshot
    2. Run: python3 scripts/generate_screenshots.py
"""

import os
import subprocess
import sys
import time

# Set up environment for headless operation BEFORE any GUI imports
os.environ['GDK_BACKEND'] = 'x11'
os.environ['XDG_SESSION_TYPE'] = 'xwayland'
os.environ['LANG'] = 'it_IT.UTF-8'
os.environ['LC_ALL'] = 'it_IT.UTF-8'
os.environ['LANGUAGE'] = 'it'

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# Import virtual display before GTK
try:
    from pyvirtualdisplay import Display
    HAS_PYVIRTUALDISPLAY = True
except ImportError:
    HAS_PYVIRTUALDISPLAY = False

# Screenshot output directory
SCREENSHOT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    'docs', 'screenshots'
)


def ensure_translations_compiled():
    """Compile Italian translations."""
    po_file = 'locale/it/LC_MESSAGES/project2screen.po'
    mo_file = 'src/project2screen/locale/it/LC_MESSAGES/project2screen.mo'
    
    if os.path.exists(po_file):
        subprocess.run([
            'msgfmt', '-o', mo_file, po_file
        ], check=True, capture_output=True)
        print(f"Compilata traduzione: {mo_file}")


def manual_screenshot_instructions():
    """Print instructions for manual screenshot generation."""
    print("\n" + "="*60)
    print("ISTRUZIONI PER GENERARE GLI SCREENSHOT MANUALMENTE")
    print("="*60)
    print("""
1. Assicurati di avere Xvfb installato:
   $ sudo dnf install xorg-x11-server-Xvfb gnome-screenshot

2. Avvia Xvfb:
   $ Xvfb :99 -screen 0 1200x800x24 &
   $ export DISPLAY=:99

3. Compila le traduzioni:
   $ msgfmt -o src/project2screen/locale/it/LC_MESSAGES/project2screen.mo locale/it/LC_MESSAGES/project2screen.po

4. Esegui l'applicazione e cattura le schermate:
   $ p2s-gui
   
   In un altro terminale:
   $ gnome-screenshot -w -f docs/screenshots/gui-main-italian.png
   (clicca sulle schede per vedere la pagina "Environment Check")
   $ gnome-screenshot -w -f docs/screenshots/gui-doctor-italian.png

5. Alternative con Python:
   Usa xwd:
   $ xwd -root -out /tmp/screenshot.xwd
   $ convert /tmp/screenshot.xwd docs/screenshots/gui-main-italian.png
""")
"""Generate screenshots for documentation from GUI application.

This script requires a graphical environment or Xvfb to be running.
Usage:
    1. Install Xvfb: sudo dnf install xorg-x11-server-Xvfb gnome-screenshot
    2. Run: python3 scripts/generate_screenshots.py
"""

import os
import subprocess
import sys
import time

# Set up environment for headless operation BEFORE any GUI imports
os.environ['GDK_BACKEND'] = 'x11'
os.environ['XDG_SESSION_TYPE'] = 'xwayland'
os.environ['LANG'] = 'it_IT.UTF-8'
os.environ['LC_ALL'] = 'it_IT.UTF-8'
os.environ['LANGUAGE'] = 'it'

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# Import virtual display before GTK
try:
    from pyvirtualdisplay import Display
    HAS_PYVIRTUALDISPLAY = True
except ImportError:
    HAS_PYVIRTUALDISPLAY = False

# Screenshot output directory
SCREENSHOT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), 
    'docs', 'screenshots'
)


def ensure_translations_compiled():
    """Compile Italian translations."""
    po_file = 'locale/it/LC_MESSAGES/project2screen.po'
    mo_file = 'src/project2screen/locale/it/LC_MESSAGES/project2screen.mo'
    
    if os.path.exists(po_file):
        subprocess.run([
            'msgfmt', '-o', mo_file, po_file
        ], check=True, capture_output=True)
        print(f"Compilata traduzione: {mo_file}")


def manual_screenshot_instructions():
    """Print instructions for manual screenshot generation."""
    print("\n" + "="*60)
    print("ISTRUZIONI PER GENERARE GLI SCREENSHOT MANUALMENTE")
    print("="*60)
    print("""
1. Assicurati di avere Xvfb installato:
   $ sudo dnf install xorg-x11-server-Xvfb gnome-screenshot

2. Avvia Xvfb:
   $ Xvfb :99 -screen 0 1200x800x24 &
   $ export DISPLAY=:99

3. Compila le traduzioni:
   $ msgfmt -o src/project2screen/locale/it/LC_MESSAGES/project2screen.mo locale/it/LC_MESSAGES/project2screen.po

4. Esegui l'applicazione e cattura le schermate:
   $ p2s-gui
   
   In un altro terminale:
   $ gnome-screenshot -w -f docs/screenshots/gui-main-italian.png
   (clicca sulle schede per vedere la pagina "Environment Check")
   $ gnome-screenshot -w -f docs/screenshots/gui-doctor-italian.png

5. Alternative con Python:
   Usa xwd:
   $ xwd -root -out /tmp/screenshot.xwd
   $ convert /tmp/screenshot.xwd docs/screenshots/gui-main-italian.png
""")


def create_placeholder_screenshots():
    """Create placeholder files indicating screenshot requirements."""
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    
    print(f"\nCreazione placeholder in {SCREENSHOT_DIR}/")
    
    # Create README in screenshots directory
    readme_path = os.path.join(SCREENSHOT_DIR, 'README.md')
    with open(readme_path, 'w') as f:
        f.write("""# Screenshot Documentation

Questi screenshot mostrano l'interfaccia utente italiana di project2screen.

## Generazione automatica

```bash
Xvfb :99 -screen 0 1200x800x24 &
export DISPLAY=:99
python3 scripts/generate_screenshots.py
```

## Generazione manuale

```bash
# Avvia l'applicazione
p2s-gui

# Cattura le schermate
gnome-screenshot -w -f docs/screenshots/gui-main-italian.png
# (passa alla scheda "Environment Check" e poi:)
gnome-screenshot -w -f docs/screenshots/gui-doctor-italian.png
```

## Contenuto delle schermate

- **gui-main-italian.png**: Schermata principale con lista ricevitori
- **gui-doctor-italian.png**: Pagina di diagnostica ambiente
""")
    print(f"Creato: {readme_path}")


def main():
    """Main entry point."""
    print("="*60)
    print("GENERAZIONE SCREENSHOT PROJECT2SCREEN")
    print("="*60)
    
    # Ensure translations are compiled
    try:
        ensure_translations_compiled()
    except Exception as e:
        print(f"Errore compilazione traduzioni: {e}")
    
    # Create screenshot directory
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    
    # Check if we have a display available
    display = os.environ.get('DISPLAY', '')
    has_display = bool(display) and os.path.exists('/tmp/.X' + display.lstrip(':'))
    
    if not has_display and not HAS_PYVIRTUALDISPLAY:
        print("\nATTENZIONE: Nessun display disponibile!")
        create_placeholder_screenshots()
        manual_screenshot_instructions()
        return 1
    
    # Try to use pyvirtualdisplay if available
    if HAS_PYVIRTUALDISPLAY:
        print("\nUtilizzo pyvirtualdisplay per creare un display virtuale...")
        try:
            with Display(visible=0, size=(1200, 800)):
                print("Display virtuale avviato.")
                print("\nNOTE: Per catturare schermate in questo ambiente,")
                print("necessiti di strumenti come xwd o gnome-screenshot")
                print("installati e accessibili.")
                
                create_placeholder_screenshots()
                manual_screenshot_instructions()
        except Exception as e:
            print(f"Errore con pyvirtualdisplay: {e}")
            create_placeholder_screenshots()
            manual_screenshot_instructions()
            return 1
    else:
        print("pyvirtualdisplay non installato.")
        create_placeholder_screenshots()
        manual_screenshot_instructions()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())