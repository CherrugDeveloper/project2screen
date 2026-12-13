// SPDX-License-Identifier: MIT
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {QuickMenuToggle, SystemIndicator} from 'resource:///org/gnome/shell/ui/quickSettings.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

const BUS_NAME = 'org.gnome.NetworkDisplays.Manager';
const OBJECT_PATH = '/org/gnome/NetworkDisplays/Manager';
const INTERFACE = 'org.gnome.NetworkDisplays.Manager';
const GUI_DESKTOP_ID = 'io.github.CherrugDeveloper.Project2Screen';

// Stati in base a GNOME Network Displays upstream da8f4de src/nd-sink.h:36-42
// (coerente con src/project2screen/cast.py); enumerate espliciti invece di intervalli numerici,
// perché i valori upstream non sono continui.
const STATE_CONNECTING = new Set([0x50, 0x100, 0x110, 0x120]);
const STATE_STREAMING = 0x1000;
const STATE_ERROR = 0x10000;

// protocol 1/2 è Miracast, 3 è Chromecast (stesso di cast.py).
const PROTOCOL_NAMES = {1: 'Miracast', 2: 'Miracast', 3: 'Chromecast'};

function protocolName(protocol) {
    return PROTOCOL_NAMES[protocol] ?? 'Protocollo sconosciuto';
}

function streamUnit(uuid) {
    return `gnome-network-displays-stream-${uuid}.service`;
}

/**
 * Converte le proprietà Displays in oggetti JS puri; genera errore se il formato
 * è errato, facendo vedere l'errore invece di ignorarlo silenziosamente.
 */
function parseDisplays(variant) {
    if (!variant)
        return [];
    const raw = variant.recursiveUnpack();
    if (!Array.isArray(raw))
        throw new Error('Displays deve essere un array');
    return raw.map(d => {
        if (typeof d.uuid !== 'string' || typeof d['display-name'] !== 'string' ||
            typeof d.protocol !== 'number' || typeof d.state !== 'number')
            throw new Error('Campi tipo errati in Displays');
        return {
            uuid: d.uuid,
            name: d['display-name'],
            protocol: d.protocol,
            state: d.state,
        };
    });
}

const Project2ScreenToggle = GObject.registerClass(
class Project2ScreenToggle extends QuickMenuToggle {
    constructor() {
        super({
            title: 'Schermo proiettore',
            iconName: 'video-display-symbolic',
            toggleMode: false,
        });
        this._proxy = null;
        this._cancellable = new Gio.Cancellable();
        this._signalIds = [];
        this._displays = [];
        this._unavailableReason = 'Connesso a GNOME Network Displays…';

        this.menu.setHeader('video-display-symbolic', 'Schermo proiettore');
        this._receiverSection = new PopupMenu.PopupMenuSection();
        this.menu.addMenuItem(this._receiverSection);
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this.menu.addAction('Apri p2s Impostazioni', () => this._openGui());

        // Clic sul pulsante durante streaming ferma; altrimenti apri menu per selezione ricevitore.
        this.connect('clicked', () => this._onClicked());
        this._render();
        this._connectProxy();
    }

    _connectProxy() {
        Gio.DBusProxy.new_for_bus(
            Gio.BusType.SESSION,
            Gio.DBusProxyFlags.NONE,
            null,
            BUS_NAME,
            OBJECT_PATH,
            INTERFACE,
            this._cancellable,
            (_source, result) => {
                try {
                    this._proxy = Gio.DBusProxy.new_for_bus_finish(result);
                } catch (e) {
                    if (e.matches(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED))
                        return;
                    this._setUnavailable(`Impossibile connettersi al Manager: ${e.message}`);
                    return;
                }
                this._signalIds.push(
                    this._proxy.connect('g-properties-changed', () => this._refresh()),
                    this._proxy.connect('notify::g-name-owner', () => this._refresh()));
                this._refresh();
            });
    }

    _setUnavailable(reason) {
        this._unavailableReason = reason;
        this._displays = [];
        this._render();
    }

    _refresh() {
        if (!this._proxy || this._proxy.get_name_owner() === null) {
            this._setUnavailable(
                'Impossibile trovare il Manager di GNOME Network Displays (non installato o versione obsoleta). Apri p2s Impostazioni.');
            return;
        }
        try {
            this._displays = parseDisplays(this._proxy.get_cached_property('Displays'));
            this._unavailableReason = null;
        } catch (e) {
            this._setUnavailable(`Impossibile analizzare risposta Manager: ${e.message}`);
            return;
        }
        this._render();
    }

    _active() {
        return this._displays.filter(
            d => STATE_CONNECTING.has(d.state) || d.state === STATE_STREAMING);
    }

    _render() {
        this._receiverSection.removeAll();

        if (this._unavailableReason !== null) {
            this.checked = false;
            this.subtitle = 'Non disponibile';
            const item = new PopupMenu.PopupMenuItem(this._unavailableReason, {reactive: false});
            item.label.clutter_text.line_wrap = true;
            this._receiverSection.addMenuItem(item);
            return;
        }

        const streaming = this._displays.find(d => d.state === STATE_STREAMING);
        const connecting = this._displays.find(d => STATE_CONNECTING.has(d.state));
        const failed = this._displays.find(d => d.state === STATE_ERROR);
        this.checked = Boolean(streaming ?? connecting);
        if (streaming)
            this.subtitle = `Streaming: ${streaming.name}`;
        else if (connecting)
            this.subtitle = `Connesso: ${connecting.name}`;
        else if (failed)
            this.subtitle = `Errore: ${failed.name}`;
        else
            this.subtitle = null;

        if (this._displays.length === 0) {
            this._receiverSection.addMenuItem(new PopupMenu.PopupMenuItem(
                'Nessun ricevitore trovato, verifica TV attiva e nella stessa rete', {reactive: false}));
            return;
        }
        for (const display of this._displays) {
            const item = new PopupMenu.PopupMenuItem(
                `${display.name} (${protocolName(display.protocol)})`);
            item.setOrnament(this._active().includes(display)
                ? PopupMenu.Ornament.DOT : PopupMenu.Ornament.NONE);
            item.connect('activate', () => this._start(display));
            this._receiverSection.addMenuItem(item);
        }
    }

    _onClicked() {
        if (this._unavailableReason !== null || this._active().length === 0) {
            // Nessuno stream attivo, il pulsante serve per selezionare ricevitore.
            this.menu.open();
            return;
        }
        this._stopAll();
    }

    _call(method, args, label) {
        this._proxy.call(
            method, args, Gio.DBusCallFlags.NONE, -1, this._cancellable,
            (proxy, result) => {
                try {
                    proxy.call_finish(result);
                } catch (e) {
                    if (e.matches(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED))
                        return;
                    Main.notifyError('Schermo proiettore', `${label} fallito: ${e.message}`);
                }
            });
    }

    _start(display) {
        this._call('StartStream', new GLib.Variant('(s)', [display.uuid]),
            `Avvia streaming su "${display.name}"`);
    }

    _stopAll() {
        for (const display of this._active()) {
            this._call('StopStream', new GLib.Variant('(s)', [streamUnit(display.uuid)]),
                `Ferma streaming "${display.name}"`);
        }
    }

    _openGui() {
        // gtk-launch è un comando bloccante, usato Gio.Subprocess per esecuzione async e verifica risultato.
        try {
            const proc = Gio.Subprocess.new(
                ['gtk-launch', GUI_DESKTOP_ID], Gio.SubprocessFlags.STDERR_PIPE);
            proc.communicate_utf8_async(null, this._cancellable, (p, result) => {
                try {
                    const [, , stderr] = p.communicate_utf8_finish(result);
                    if (!p.get_successful())
                        Main.notifyError('Schermo proiettore', `Impossibile aprire p2s Impostazioni: ${stderr.trim() || 'p2s-gui non installato?'}`);
                } catch (e) {
                    if (!e.matches(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED))
                        Main.notifyError('Schermo proiettore', `Impossibile aprire p2s Impostazioni: ${e.message}`);
                }
            });
        } catch (e) {
            Main.notifyError('Schermo proiettore', `Impossibile aprire p2s Impostazioni: ${e.message}`);
        }
        this.menu.close();
    }

    destroy() {
        this._cancellable.cancel();
        if (this._proxy) {
            for (const id of this._signalIds)
                this._proxy.disconnect(id);
            this._proxy = null;
        }
        this._signalIds = [];
        super.destroy();
    }
});

const Project2ScreenIndicator = GObject.registerClass(
class Project2ScreenIndicator extends SystemIndicator {
    constructor() {
        super();
        this._toggle = new Project2ScreenToggle();
        this.quickSettingsItems.push(this._toggle);
        // Mostra icona pannello solo durante streaming.
        this._indicator = this._addIndicator();
        this._indicator.iconName = 'video-display-symbolic';
        this._toggle.bind_property('checked', this._indicator, 'visible',
            GObject.BindingFlags.SYNC_CREATE);
    }

    destroy() {
        this._toggle.destroy();
        this.quickSettingsItems = [];
        super.destroy();
    }
});

export default class Project2ScreenExtension extends Extension {
    enable() {
        this._indicator = new Project2ScreenIndicator();
        Main.panel.statusArea.quickSettings.addExternalIndicator(this._indicator);
    }

    disable() {
        this._indicator?.destroy();
        this._indicator = null;
    }
}