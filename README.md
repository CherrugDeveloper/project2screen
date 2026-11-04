# Project2Screen

![Version](https://img.shields.io/badge/version-0.1.0-blue)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Fedora 的無線投影診斷與入口**。`p2s` 沿用 GNOME Network Displays 的 Miracast／Chromecast 發送端，不自行實作協定。需要 Python 3.12 以上、桌面工作階段及相容接收端。

## RPM 安裝與快速開始

從 [GitHub Releases](https://github.com/AquilaWei/project2screen/releases/latest) 下載符合 Fedora 44 的 `project2screen-*.noarch.rpm`，在下載目錄執行：

```bash
sudo dnf install ./project2screen-*.rpm
p2s-gui
```

**目前 repo 網址是預留 placeholder，尚未建立遠端或發佈可下載檔案。** RPM 建置與 GUI 功能仍待本階段實機驗收；以下是正式發佈後的安裝方式。

RPM 會安裝 CLI、GUI、桌面入口、圖示及擴充套件。安裝後先登出再登入，接著啟用：

```bash
gnome-extensions enable project2screen@aquilawei.github.io
```

再登出／登入後，快速設定應出現「投影螢幕」。擴充套件整合尚待驗證。若使用獨立 zip，可先執行 `gnome-extensions install --force project2screen@aquilawei.github.io.shell-extension.zip`，再依上述方式啟用。

CLI 入口：

```bash
p2s doctor
p2s doctor --json
p2s setup --dry-run
p2s cast
p2s cast --stop
```

## 從原始碼安裝

```bash
pip install --user .
# 或
pipx install .
p2s doctor
p2s setup --dry-run
p2s cast
```

請確保 `~/.local/bin` 在 PATH 中。安裝系統依賴需要 Fedora 的套件來源；H.264 編碼器是否可用受來源與硬體影響。

**診斷**：`p2s doctor` 顯示 OK／WARN／FAIL、證據及修正參考；有 FAIL 時回傳 1。`p2s doctor --json` 提供相同欄位的 JSON。AccessDenied 是無法判定，不代表硬體不支援。安裝套件不能修好不支援 P2P 的硬體；仍須確認驅動與 NetworkManager 設定。

**設定**：`p2s setup --dry-run` 僅讀取系統、列出計畫，完全不執行變更。`p2s setup` 先列出 dnf／firewall-cmd 指令，輸入 `y` 才用 sudo 執行；`p2s setup --yes` 跳過確認。會略過已安裝套件與已開埠；其他手動修正參考不會自動執行。失敗立即停止，可能已有部分設定完成。

防火牆檢查與修正針對 **預設 zone**，runtime／permanent 分開處理，不自動 reload。若 Wi-Fi/P2P 使用其他 zone，請另行驗證；GND 本身會管理 P2P 專用 zone。TCP 7236 是 RTSP，7250 是 MICE 信令。RTP/RTCP UDP 由接收端協商，沒有固定埠可盲目開放；因此保留 WARN，不會自動新增廣泛 UDP 規則。Flatpak 內的 GStreamer 元件無法由主機 gst-inspect 證明，必須在 GND UI 驗證。

**投影**：`p2s cast` 偵測新版 Manager D-Bus 介面，列出接收端後輸入編號並送出 StartStream。`p2s cast --stop` 停止 Manager 列出的作用中串流。這是啟動要求，不保證已成功出畫面；仍須同意 portal 分享並完成接收端授權。掃描是當下快照，尚未出現接收端可稍後重試。

舊版或 Manager 未啟動時，清楚顯示 UI 入口，選擇後透過桌面捷徑開啟 GND；**掃描、選擇、開始與停止須在其視窗操作**。CLI 不宣稱已自動控制舊版接收端。需要 `gtk-launch` 與已註冊的 GND desktop entry。D-Bus 控制查證和本機結果見 [驗證紀錄](docs/verification.md)。

## GNOME 快捷鍵

RPM 已提供 GUI 入口；從原始碼安裝時才需要：

```bash
mkdir -p ~/.local/share/applications
cp data/io.github.aquilawei.Project2Screen.desktop ~/.local/share/applications/
```

以下新增 Super+K，保留既有自訂快捷鍵；使用絕對路徑避免 GNOME 的 PATH 差異：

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

快捷鍵衝突請到「設定 → 鍵盤 → 自訂快捷鍵」調整。

## 開發與驗收

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
ruff check .
ruff format --check .
pytest -q
```

測試使用注入 runner／backend，無需 root、電視或真實系統指令。實機尚待驗收：

- 電視 Miracast 與 Chromecast 能被掃描、正確列出。
- Portal 授權後成功投影，畫面、聲音與延遲可接受。
- 不同驅動、Flatpak codec、實際 P2P zone 與 UDP 防火牆可用。
- 新版 Manager 的發現／啟動／停止可用；舊版 UI fallback 正常。
- 停止、拒絕授權或斷線後可恢復並再次連線。

CLI 實機驗收已通過並建立本機版本 tag；GUI 功能仍須依下方清單驗收，不發佈。

## 共用 API

`ReceiverService(backend)` 提供 `discover/start/stop/status`；`ReceiverStatus` 是不可變的狀態與目前接收端，直接來自 Manager 的 state，不以啟動要求推測成功。`DiagnosticsService(runner)` 提供 `check/plan/execute`。這些 API 是同步操作，GUI 必須在背景執行；後端不可用與操作失敗會往上傳。


## GTK 圖形入口

GUI 需要 Fedora GNOME、GTK4、libadwaita 與 PyGObject。依賴安裝由使用者執行：

```bash
sudo dnf install python3-gobject gtk4 libadwaita gnome-network-displays
python3 -m venv --system-site-packages .venv-gui
source .venv-gui/bin/activate
pip install -e '.[dev]'
p2s-gui
```

一般開發 venv 沒有系統 GI 時，CLI 仍可用，GUI widget 測試會自動 skip。視窗提供接收端掃描、連線、中斷與每三秒查詢 Manager 狀態；舊版則顯示「開啟 GNOME Network Displays」供手動操作。環境檢查頁可先查看診斷，按「一鍵修正」會列出完整 pkexec 指令，確認後才要求管理員授權。GUI 的 dnf 使用 `-y`，確認對話框即為執行前確認；失敗會停止並顯示錯誤。一鍵修正進行期間不能關閉視窗，避免中途遺棄安裝。其他頁面保持可操作，阻塞操作在背景執行。

![投影主頁](docs/screenshots/gui-main.png)
![環境檢查](docs/screenshots/gui-doctor.png)

圖示與 desktop ID 為 `io.github.aquilawei.Project2Screen`。RPM 會安裝 desktop／圖示；從原始碼手動安裝圖示可執行：

```bash
mkdir -p ~/.local/share/icons/hicolor/scalable/apps
cp data/icons/hicolor/scalable/apps/io.github.aquilawei.Project2Screen.svg ~/.local/share/icons/hicolor/scalable/apps/
```

GUI 驗收仍需使用者實測：真實電視掃描／連線／停止、斷線恢復、portal 授權，以及 pkexec 一鍵修正。這次只以 mock 驗證修正流程，沒有執行系統變更。Shell 擴充套件仍由其他 worker 開發，整合後需要重建 RPM 驗證。


## 重現 Fedora 44 建置

需要已安裝並可使用的 rootless Podman、Python 3 和 tar；腳本會拉取 Fedora 44 映像，僅在容器內安裝建置／執行相依套件，不修改主機系統。

```bash
packaging/build-rpm.sh
# 擴充套件尚未整合時，僅供開發驗證：
packaging/build-rpm.sh --without-extension
```

產物在 `dist/`（不提交 git）。版號只取自 pyproject，spec 透過 `p2s_version` macro 接收；腳本先建置並跑 RPM `%check`，再啟動另一個乾淨 Fedora 44 容器安裝 RPM，執行 `p2s --version` 與 GUI 匯入驗證。正式 CI 不允許略過擴充套件。

Push／PR 會在 Fedora 44 跑 ruff 與 Xvfb GTK 測試；版本 tag 的 Release workflow 依序檢查 tag／版號、測試、建置 RPM 與 extension zip、乾淨容器安裝驗證、產生 SHA256SUMS，全部成功後才以 CHANGELOG 對應版本段落建立 Release。這些流程尚未在 GitHub 實跑，也沒有推送任何 tag。
