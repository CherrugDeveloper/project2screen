# Project2Screen

![Version](https://img.shields.io/badge/version-0.1.0-blue)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Fedora 的無線投影診斷與入口**。`p2s` 沿用 GNOME Network Displays 的 Miracast／Chromecast 發送端，不自行實作協定。需要 Python 3.12 以上、桌面工作階段及相容接收端。

## **快速安裝與測試（本機 RPM）**

在專案目錄依序操作：

1. 如果曾用 pip 安裝過，先移除，避免 `~/.local/bin` 的舊版優先被執行：

   ```bash
   pip uninstall -y project2screen
   ```

2. `packaging/build-rpm.sh` 建好的 RPM 位於 `dist/project2screen-<版本>-1.fc44.noarch.rpm`。安裝：

   ```bash
   sudo dnf install ./dist/project2screen-*.noarch.rpm
   ```

3. 確認版本並檢查環境，依 doctor 提示處理 FAIL：

   ```bash
   p2s --version
   p2s doctor
   ```

4. **電視先開啟螢幕鏡像／投影模式**，再執行以下指令，或從應用程式選單開「Project2Screen」：

   ```bash
   p2s-gui
   ```

   按重新掃描、選取電視並連線；同意螢幕分享與電視端授權。

5. 啟用擴充套件：

   ```bash
   gnome-extensions enable project2screen@aquilawei.github.io
   ```

   接著**登出再登入**。右上角快速設定（Wi-Fi／藍牙那個選單）會出現「投影螢幕」，投影中時工具列會顯示螢幕圖示。若剛安裝後 enable 找不到擴充套件，先登出登入，再啟用並重新登入。

找不到按鈕時，執行以下指令排查：

```bash
gnome-extensions info project2screen@aquilawei.github.io
journalctl --user -b | grep -i project2screen
```

移除：

```bash
sudo dnf remove project2screen
```

### 實機驗收清單

- [ ] 版本正確，doctor 的 FAIL 已處理。
- [ ] GUI 能掃描到電視，授權後成功投影，畫面、聲音與延遲可接受。
- [ ] 快速設定能選取電視並投影，工具列顯示螢幕圖示。
- [ ] GUI 與快速設定均能停止，狀態與圖示恢復。
- [ ] 拒絕授權、斷線後能重新掃描並再次連線。
- [ ] 環境檢查的一鍵修正先列出指令，確認後才透過 pkexec 授權執行。
- [ ] 安裝 RPM 後，CLI、GUI、應用程式選單與擴充套件皆可使用。

## GUI 與 CLI

![投影主頁](docs/screenshots/gui-main.png)
![環境檢查](docs/screenshots/gui-doctor.png)

GUI 提供掃描、連線、中斷與狀態顯示。環境檢查頁的一鍵修正先預覽指令，確認後才要求管理員授權；阻塞操作在背景執行。

```bash
p2s doctor
p2s doctor --json
p2s setup --dry-run
p2s setup
p2s cast
p2s cast --stop
```

## GitHub Releases 安裝（發佈後）

發佈後從 [GitHub Releases](https://github.com/AquilaWei/project2screen/releases/latest) 下載 Fedora 44 RPM，在下載目錄執行：

```bash
sudo dnf install ./project2screen-*.rpm
```

再依上方步驟檢查與啟用擴充套件。網址目前為預留位置，尚無公開發行檔案。獨立 zip 可先安裝，再啟用並登出登入：

```bash
gnome-extensions install --force project2screen@aquilawei.github.io.shell-extension.zip
```

doctor 回報 OK／WARN／FAIL，有 FAIL 時回傳 1；AccessDenied 表示無法判定。setup 的 dry-run 只列計畫；正式執行輸入 y 後才用 sudo，失敗即停止，可能已完成部分變更。防火牆修正針對預設 zone，UDP 埠由接收端協商，不自動廣泛開放。

cast 列出接收端供選號；開始要求不保證已成功出畫面，仍需完成 portal 與電視授權。舊版 GND 沒有 Manager 時，請在開啟的 GNOME Network Displays 視窗內掃描、選擇、開始及停止投影。詳見 [控制介面驗證](docs/verification.md)。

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

## 開發者

### 原始碼安裝與測試

GUI 開發先安裝系統依賴，並讓 venv 可讀取 GI：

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

測試使用注入 runner／backend，不執行主機特權變更；缺少 GI 或 display 時 widget 測試自動 skip。僅需 CLI 亦可用 `pip install --user .` 或 `pipx install .`，並確保 `~/.local/bin` 在 PATH 中。

### 共用 API

`ReceiverService(backend)` 提供 `discover/start/stop/status`；`ReceiverStatus` 是不可變的狀態與目前接收端，直接來自 Manager 的 state，不以啟動要求推測成功。`DiagnosticsService(runner)` 提供 `check/plan/execute`。這些 API 是同步操作，GUI 必須在背景執行；後端不可用與操作失敗會往上傳。

### 建置與 CI

需要已安裝並可使用的 rootless Podman、Python 3 和 tar；腳本會拉取 Fedora 44 映像，僅在容器內安裝建置／執行相依套件，不修改主機系統。

```bash
packaging/build-rpm.sh
```

產物在 `dist/`（不提交 git）。版號只取自 pyproject，spec 透過 `p2s_version` macro 接收；腳本先建置並跑 RPM `%check`，再啟動另一個乾淨 Fedora 44 容器安裝 RPM，執行 `p2s --version` 與 GUI 匯入驗證。正式 CI 不允許略過擴充套件。

Push／PR 會在 Fedora 44 跑 ruff 與 Xvfb GTK 測試；版本 tag 的 Release workflow 依序檢查 tag／版號、測試、建置 RPM 與 extension zip、乾淨容器安裝驗證、產生 SHA256SUMS，全部成功後才以 CHANGELOG 對應版本段落建立 Release。這些流程尚未在 GitHub 實跑，也沒有推送任何 tag。
