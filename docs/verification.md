# 交付驗證

命令在 repository 根目錄執行。已建立 `.venv`，以 `.venv/bin/pip install -e '.[dev]'` 安裝成功；第一次 sandbox 內因 DNS 失敗，經核准在 sandbox 外重試成功。未執行任何 sudo 系統變更。

## 自動化測試原始輸出

```text
$ .venv/bin/ruff check .
All checks passed!
```

```text
$ .venv/bin/ruff format --check .
12 files already formatted
```

```text
$ .venv/bin/pytest -q
........................................                                 [100%]
40 passed in 0.03s
```

以上三項 exit code 均為 0。測試不啟動真實系統指令。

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

