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
const GUI_DESKTOP_ID = 'io.github.aquilawei.Project2Screen';

// 狀態值對照 GNOME Network Displays upstream da8f4de src/nd-sink.h:36-42
// （與 src/project2screen/cast.py 的集合一致）；刻意列舉而非用數值範圍，
// 因為 upstream 的值並不連續。
const STATE_CONNECTING = new Set([0x50, 0x100, 0x110, 0x120]);
const STATE_STREAMING = 0x1000;
const STATE_ERROR = 0x10000;

// protocol 1/2 為 Miracast，3 為 Chromecast（同 cast.py）。
const PROTOCOL_NAMES = {1: 'Miracast', 2: 'Miracast', 3: 'Chromecast'};

function protocolName(protocol) {
    return PROTOCOL_NAMES[protocol] ?? '未知協定';
}

function streamUnit(uuid) {
    return `gnome-network-displays-stream-${uuid}.service`;
}

/**
 * 將 Displays 屬性轉成純 JS 物件；格式不符時丟出錯誤，
 * 讓呼叫端顯示出來而不是默默忽略。
 */
function parseDisplays(variant) {
    if (!variant)
        return [];
    const raw = variant.recursiveUnpack();
    if (!Array.isArray(raw))
        throw new Error('Displays 必須是陣列');
    return raw.map(d => {
        if (typeof d.uuid !== 'string' || typeof d['display-name'] !== 'string' ||
            typeof d.protocol !== 'number' || typeof d.state !== 'number')
            throw new Error('Displays 項目欄位型別錯誤');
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
            title: '投影螢幕',
            iconName: 'video-display-symbolic',
            toggleMode: false,
        });
        this._proxy = null;
        this._cancellable = new Gio.Cancellable();
        this._signalIds = [];
        this._displays = [];
        this._unavailableReason = '正在連線至 GNOME Network Displays…';

        this.menu.setHeader('video-display-symbolic', '投影螢幕');
        this._receiverSection = new PopupMenu.PopupMenuSection();
        this.menu.addMenuItem(this._receiverSection);
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this.menu.addAction('開啟 p2s 設定', () => this._openGui());

        // 投影中點按鈕即停止；否則展開選單讓使用者選接收端。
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
                    this._setUnavailable(`無法連線至 Manager：${e.message}`);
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
                '找不到 GNOME Network Displays 的 Manager（未安裝或版本過舊）。請開啟 p2s 設定。');
            return;
        }
        try {
            this._displays = parseDisplays(this._proxy.get_cached_property('Displays'));
            this._unavailableReason = null;
        } catch (e) {
            this._setUnavailable(`Manager 回覆無法解析：${e.message}`);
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
            this.subtitle = '無法使用';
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
            this.subtitle = `投影中：${streaming.name}`;
        else if (connecting)
            this.subtitle = `連線中：${connecting.name}`;
        else if (failed)
            this.subtitle = `錯誤：${failed.name}`;
        else
            this.subtitle = null;

        if (this._displays.length === 0) {
            this._receiverSection.addMenuItem(new PopupMenu.PopupMenuItem(
                '尚未發現接收端，請確認電視已開啟並在同一網路', {reactive: false}));
            return;
        }
        for (const display of this._displays) {
            const item = new PopupMenu.PopupMenuItem(
                `${display.name}（${protocolName(display.protocol)}）`);
            item.setOrnament(this._active().includes(display)
                ? PopupMenu.Ornament.DOT : PopupMenu.Ornament.NONE);
            item.connect('activate', () => this._start(display));
            this._receiverSection.addMenuItem(item);
        }
    }

    _onClicked() {
        if (this._unavailableReason !== null || this._active().length === 0) {
            // 沒有可停止的串流時，按鈕的用途是讓使用者選接收端。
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
                    Main.notifyError('投影螢幕', `${label}失敗：${e.message}`);
                }
            });
    }

    _start(display) {
        this._call('StartStream', new GLib.Variant('(s)', [display.uuid]),
            `開始投影到「${display.name}」`);
    }

    _stopAll() {
        for (const display of this._active()) {
            this._call('StopStream', new GLib.Variant('(s)', [streamUnit(display.uuid)]),
                `停止投影「${display.name}」`);
        }
    }

    _openGui() {
        // gtk-launch 為阻塞式程式，用 Gio.Subprocess 非同步執行並檢查結果。
        try {
            const proc = Gio.Subprocess.new(
                ['gtk-launch', GUI_DESKTOP_ID], Gio.SubprocessFlags.STDERR_PIPE);
            proc.communicate_utf8_async(null, this._cancellable, (p, result) => {
                try {
                    const [, , stderr] = p.communicate_utf8_finish(result);
                    if (!p.get_successful())
                        Main.notifyError('投影螢幕', `無法開啟 p2s 設定：${stderr.trim() || '未安裝 p2s-gui？'}`);
                } catch (e) {
                    if (!e.matches(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED))
                        Main.notifyError('投影螢幕', `無法開啟 p2s 設定：${e.message}`);
                }
            });
        } catch (e) {
            Main.notifyError('投影螢幕', `無法開啟 p2s 設定：${e.message}`);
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
        // 只在投影中顯示面板圖示。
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
