# Estensione Schermo proiettore GNOME Shell

Aggiunge il pulsante "Schermo proiettore" nelle impostazioni rapide, simile alla funzionalità "Proiezione" di Windows 11.

L'estensione comunica direttamente con il Manager di GNOME Network Displays tramite bus di sessione, **senza chiamare Python**.

- **Elenco ricevitori**: ogni voce mostra nome e protocollo (Miracast / Chromecast), un click avvia la proiezione
- **In proiezione**: il pulsante si illumina mostrando "Proiettando: <nome>", chiudendo il pulsante si ferma
- **Apri impostazioni p2s**: esegue `gtk-launch io.github.CherrugDeveloper.Project2Screen`
- **Manager non esistente** (non installato o versione obsoleta): il menu mostra un messaggio e può aprire l'interfaccia grafica

Attualmente supporta GNOME Shell **51** (Fedora 45). Licenza MIT.

## Sviluppo

```bash
cd extension
npm install          # Install eslint
npm run lint         # Controlla extension.js
make pack            # Output in build/project2screen@CherrugDeveloper.github.io.shell-extension.zip
make install         # Pack e installa in ~/.local/share/gnome-shell/extensions/
```

Per abilitare (su Wayland serve riavvio Shell):

```bash
gnome-extensions enable project2screen@CherrugDeveloper.github.io
```

Test annidati:

```bash
dbus-run-session gnome-shell --devkit
```

## Fonti valori stato

L'enumerazione corrisponde agli stati di GNOME Network Displays upstream `da8f4de` in `src/nd-sink.h:36-42`, 
coerente con `src/project2screen/cast.py`: `0x50`, `0x100`, `0x110`, `0x120` sono in connessione,
`0x1000` è in proiezione, `0x10000` è errore.