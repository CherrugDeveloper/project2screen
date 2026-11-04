# 投影螢幕 GNOME Shell 擴充套件

在右上角快速設定加入「投影螢幕」按鈕，效果類似 Windows 11 的「投影」。
擴充套件直接透過 session bus 與 GNOME Network Displays 的 Manager 溝通，**不呼叫 Python**。

- **接收端清單**：每項顯示名稱與協定（Miracast / Chromecast），點一下開始投影
- **投影中**：按鈕亮起並顯示「投影中：<名稱>」；關閉按鈕即停止
- **開啟 p2s 設定**：執行 `gtk-launch io.github.aquilawei.Project2Screen`
- **Manager 不存在**（未安裝或版本過舊）：選單顯示提示，並可開啟 GUI

目前支援 GNOME Shell **50**（Fedora 44），授權 MIT。

## 開發

```bash
cd extension
npm install          # 安裝 eslint
npm run lint         # 檢查 extension.js
make pack            # 輸出 build/project2screen@aquilawei.github.io.shell-extension.zip
make install         # 打包並安裝到 ~/.local/share/gnome-shell/extensions/
```

啟用（Wayland 需重新登入讓 Shell 重新掃描）：

```bash
gnome-extensions enable project2screen@aquilawei.github.io
```

嵌套測試：

```bash
dbus-run-session gnome-shell --devkit
```

## 狀態值來源

狀態列舉對照 GNOME Network Displays upstream `da8f4de` 的 `src/nd-sink.h:36-42`，
與 `src/project2screen/cast.py` 一致：`0x50`、`0x100`、`0x110`、`0x120` 為連線中，
`0x1000` 為投影中，`0x10000` 為錯誤。
