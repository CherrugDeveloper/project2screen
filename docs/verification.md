# 交付驗證

命令在 repository 根目錄執行。已建立 `.venv`，以 `.venv/bin/pip install -e '.[dev]'` 安裝成功；第一次 sandbox 內因 DNS 失敗，經核准在 sandbox 外重試成功。未執行任何 sudo 系統變更。

## 自動化測試原始輸出（PM 修正後）

```text
$ .venv/bin/ruff check .
All checks passed!
```

```text
$ .venv/bin/ruff format --check .
14 files already formatted
```

```text
$ .venv/bin/pytest -q
........................................................                 [100%]
56 passed in 0.06s
```

以上三項 exit code 均為 0。所有 subprocess 互動執行以 mock 驗證，未實際執行 sudo/dnf 安裝。下方 Fedora 輸出保留初次交付的實測結果，本次沒有重跑實機診斷或投影。

## Fedora 實際輸出

sandbox 內 D-Bus/netlink 被拒絕；以下是核准在 sandbox 外執行的唯讀命令。

```text
$ .venv/bin/p2s doctor
[OK] Wi-Fi P2P modes: 檢查通過
[OK] NetworkManager P2P device: 檢查通過
[OK] NetworkManager: 檢查通過
[WARN] wpa_supplicant P2P: Error: GDBus.Error:org.freedesktop.DBus.Error.AccessDenied: Sender is not authorized to send message；無權讀取，不能判定 P2P 狀態
[FAIL] GNOME Network Displays: 尚未安裝
  修正參考：sudo dnf install gnome-network-displays
[OK] H264 encoder: openh264enc, vah264enc
[OK] MPEG-TS mux: mpegtsmux
[OK] PipeWire source: pipewiresrc
[OK] Firewall runtime 7236/tcp: 1025-65535/tcp 1025-65535/udp
[OK] Firewall runtime 7250/tcp: 1025-65535/tcp 1025-65535/udp
[OK] Firewall permanent 7236/tcp: 1025-65535/tcp 1025-65535/udp
[OK] Firewall permanent 7250/tcp: 1025-65535/tcp 1025-65535/udp
[WARN] RTP UDP: RTP/RTCP UDP 埠由接收端協商；無固定可預開埠。請實測防火牆與 P2P zone。
[OK] Session: wayland
[OK] ScreenCast portal: 檢查通過
exit=1
```

```text
$ .venv/bin/p2s setup --dry-run
sudo dnf install gnome-network-displays
exit=0
```

## 控制介面查證

以 `git clone --depth 1 https://github.com/GNOME/gnome-network-displays.git /tmp/p2s-upstream` 取得 GNOME 官方唯讀 mirror，`git rev-parse HEAD` 為 `da8f4de9e87c64c37cb2d70720d876c2b4045f98`。以 rg 搜尋 GOption、application、D-Bus、port，再閱讀下列原始碼：

- [app/main.c](https://github.com/GNOME/gnome-network-displays/blob/da8f4de9e87c64c37cb2d70720d876c2b4045f98/src/app/main.c)：一般 GtkApplication 啟動，未註冊接收端選擇／開始／停止 CLI 選項。
- [Manager XML](https://github.com/GNOME/gnome-network-displays/blob/da8f4de9e87c64c37cb2d70720d876c2b4045f98/src/org.gnome.NetworkDisplays.Manager.xml)：Displays (aa{sv})、StartStream(UUID) → unit、StopStream(unit)。protocol 1/2 為 Miracast，3 為 Chromecast。
- [nd-manager.c](https://github.com/GNOME/gnome-network-displays/blob/da8f4de9e87c64c37cb2d70720d876c2b4045f98/src/nd-manager.c)：session bus `org.gnome.NetworkDisplays.Manager`，物件 `/org/gnome/NetworkDisplays/Manager`；串流 unit 命名為 `gnome-network-displays-stream-<uuid>.service`。
- [wfd-server.c](https://github.com/GNOME/gnome-network-displays/blob/da8f4de9e87c64c37cb2d70720d876c2b4045f98/src/wfd/wfd-server.c)：RTSP TCP 7236；nd-wfd-mice-provider.c 是 TCP 7250 信令；wfd-client.c 查詢 `wfd_client_rtp_ports`，RTP UDP 是接收端協商值，並非固定 5000/5001。

實作以 gdbus introspect 偵測 Manager，busctl JSON 讀 Displays，呼叫開始／停止。沒有介面則提供明確 UI 選項，透過 gtk-launch 啟動，舊版停止仍須手動操作。沒有假裝列出了舊版實際接收端。

本機 rpm 與 flatpak 均未安裝 GND，故無法實測 `--help` 或 live Manager；查證來自固定 revision 原始碼，控制流程僅由 mock 驗證。新版介面在 Fedora 套件上的可用性仍待實機驗收。

## 剩餘風險

- 尚未安裝或真實啟動 GND，沒有電視端到端測試；畫面、聲音、延遲、拒絕授權和斷線恢復均待驗收。
- wpa_supplicant 拒絕讀取，P2P 能力仍有未知；沒有以 sudo 修改 D-Bus 政策。
- 防火牆只驗證預設 zone，不代表 P2P 或其他網卡 zone；UDP 是協商結果，必須實測。
- 主機 codec 不代表 Flatpak sandbox codec；desktop activation 成功只表示送出啟動要求，GUI 後續錯誤須在 UI 確認。
- 沒有升版、tag、push 或發佈。

## PM 修正一：互動式設定執行

先加入回歸測試，在舊實作確認 exit code 1；原始輸出如下：

```text
$ .venv/bin/pytest -q tests/test_diagnostics.py -k 'setup_executes_mutations_only or setup_interactive_failure'
FF                                                                       [100%]
=================================== FAILURES ===================================
________ test_setup_executes_mutations_only_through_interactive_runner _________

    def test_setup_executes_mutations_only_through_interactive_runner():
        runner = Mock()
        runner.run.return_value = Result(0)
        runner.run_interactive.return_value = 0
        execute([["sudo", "dnf", "install", "iw"]], runner)
>       assert runner.method_calls == [("run_interactive", (["sudo", "dnf", "install", "iw"],), {})]
E       AssertionError: assert [call.run(['s...tall', 'iw'])] == [('run_intera... 'iw'],), {})]
E
E         At index 0 diff: call.run(['sudo', 'dnf', 'install', 'iw']) != ('run_interactive', (['sudo', 'dnf', 'install', 'iw'],), {})
E         Use -v to get more diff

tests/test_diagnostics.py:100: AssertionError
_________ test_setup_interactive_failure_reports_exit_code_and_command _________

    def test_setup_interactive_failure_reports_exit_code_and_command():
        runner = Mock()
        runner.run.return_value = Result(0)
        runner.run_interactive.return_value = 42
>       with pytest.raises(RuntimeError, match="exit code 42.*sudo dnf install iw"):
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE RuntimeError

tests/test_diagnostics.py:107: Failed
=========================== short test summary info ============================
FAILED tests/test_diagnostics.py::test_setup_executes_mutations_only_through_interactive_runner
FAILED tests/test_diagnostics.py::test_setup_interactive_failure_reports_exit_code_and_command
2 failed, 27 deselected in 0.03s
```

修正後的完整檢查（各 exit code 0；subprocess 全部 mock，未執行 sudo 安裝）：

```text
$ .venv/bin/ruff check .
All checks passed!
```

```text
$ .venv/bin/ruff format --check .
14 files already formatted
```

```text
$ .venv/bin/pytest -q
............................................                             [100%]
44 passed in 0.04s
```


## PM 修正二：限制錯誤轉換邊界

CLI 不再攔截 KeyError／TypeError；新增測試確認程式錯誤會向外傳遞。Manager 回覆在後端驗證 Displays 容器、必要欄位與型別，JSON／KeyError／TypeError 轉成具解析訊息的 RuntimeError，使用 `raise ... from error` 保留 cause。畸形回覆與 receiver 解碼都有測試。非數字選號回傳「請輸入接收端編號」，不啟動投影。最終完整檢查原始輸出已更新於本文件頂端（56 passed）。

互動設定的終端機繼承、無 timeout、非零 exit code、啟動找不到指令皆以 mock 驗證；依規範未實際修改系統。實際 sudo/dnf 長時間下載、GND／電視投影及既有剩餘風險仍待實機驗收。


# 共用核心與 GUI 階段交付

使用者已確認 CLI 實機驗收通過。依序提交 MIT 授權、單獨版本收尾及共用 API；本機 annotated `v0.1.0` 指向 release commit，沒有 push。GUI 仍屬未發佈功能，不升到下一個 minor。`extension/` 未改動，本階段未製作 RPM 或 CI。

## 狀態來源與共用 API

共用 ReceiverService 提供 discover/start/stop/status，DiagnosticsService 提供 check/plan/execute。CLI 也透過相同 API。同步操作失敗向上傳，GUI 將它們放在單一背景工作佇列，以 GLib.idle_add 回傳結果並替換不可變 ViewModel。

狀態值查證：`rg -n 'ND_SINK_STATE|0x' /tmp/p2s-upstream/src/nd-sink.h`，revision da8f4de9e87c64c37cb2d70720d876c2b4045f98 的第 36–42 行：DISCONNECTED=0、ENSURE_FIREWALL=0x50、WAIT_P2P=0x100、WAIT_SOCKET=0x110、WAIT_STREAMING=0x120、STREAMING=0x1000、ERROR=0x10000。stop 已改用明確集合，status 對應 idle/connecting/streaming/error，附帶目前接收端；未知狀態回報錯誤。

## 最終檢查原始輸出

已重新執行 `.venv/bin/pip install -e '.[dev]'` 成功，更新 console scripts。一般 venv 未開 system-site-packages，因此 GI widget 測試會 skip；另外使用系統 GI 實際跑完所有測試。

```text
$ .venv/bin/ruff check .
All checks passed!
```

```text
$ .venv/bin/ruff format --check .
22 files already formatted
```

```text
$ .venv/bin/pytest -q
..................................................................sssss. [ 74%]
.........................                                                [100%]
92 passed, 5 skipped in 0.07s
```

```text
$ PYTHONPATH=/usr/lib64/python3.14/site-packages .venv/bin/pytest -q
........................................................................ [ 74%]
.........................                                                [100%]
=============================== warnings summary ===============================
tests/test_gui_widgets.py::test_gui_window_can_be_created_without_host_commands
  /usr/lib64/python3.14/site-packages/gi/overrides/__init__.py:159: PyGIDeprecationWarning: GLib.unix_signal_add_full is deprecated; use GLibUnix.signal_add_full instead
    value = getattr(proxy, attr)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
97 passed, 1 warning in 0.20s
```

四項均 exit 0。最後一項在 sandbox 外使用桌面 D-Bus 執行；一項 warning 來自系統 PyGObject 的 deprecated GLib override，非應用程式。早期測試曾因 sandbox 拒絕 application registration、以及重複註冊相同 application ID 而失敗；已改用 module-scoped test application，以上為修正後結果。互動安裝、pkexec、確認／取消及失敗流程全部使用 mock，沒有實際修改系統。

## GUI 本機啟動與截圖

以 `/tmp/p2s-gui-capture.py` 呼叫 `project2screen.gui.main()`（與 p2s-gui console entry 相同），使用 production Application、真實 SystemRunner 與真實桌面／D-Bus，未替換接收端或診斷資料。命令：

```bash
PYTHONPATH=/usr/lib64/python3.14/site-packages .venv/bin/python /tmp/p2s-gui-capture.py
```

擷取方法：啟動後由 GLib timer 於第 6 秒使用 Gtk.WidgetPaintable → Gtk.Snapshot → native Gsk renderer.render_texture → save_to_png；切至環境檢查頁再等待 8 秒擷取第二張。關閉視窗後 exit 0。這是實際 GTK 視窗，不是設計 mockup。

- [主頁](screenshots/gui-main.png)：760×640，Manager 不可用，顯示明確提示與開啟 GND 按鈕。
- [環境檢查](screenshots/gui-doctor.png)：760×640，真實檢查結果。本機現在已安裝 rpm GND，與初次交付紀錄不同。

啟動時系統主題發出 libadwaita `gtk-application-prefer-dark-theme` 不支援警告；視窗可正常呈現。未修改使用者主題。沒有使用 pkexec 執行任何修正。

## 待實機驗收／限制

- GUI 對電視的掃描、投影、停止、斷線恢復與分享授權仍須驗收。
- 此機未提供 Manager，GUI 的 Manager 連線／狀態流程由 mock 驗證，舊版引導畫面則已實際呈現。
- pkexec 實際授權與安裝只驗證 mock，包括取消與非零 exit code；未修改系統。
- 背景作業執行時操作按鈕暫停，視窗仍可切頁；修正執行中禁止關閉，避免遺棄特權安裝。主頁每三秒查詢狀態，舊版模式不查詢不可用 Manager。
- desktop 與圖示只在 repo，尚未安裝至主機。Shell 擴充套件由其他 worker 負責；RPM／CI 是下一階段。
