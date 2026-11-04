# RPM、CI 與 README 階段驗證

版本維持 pyproject.toml 的 0.1.0；未新增 tag、未移動既有 tag、未 push 或建立遠端 repo。本階段未修改 extension/。

## 空清單修正

`0c02b0f fix: explain empty receiver discovery in GUI` 已加入 Adw.StatusPage。純 Python model 測試確認空清單顯示「尚未發現接收端，請確認電視已開啟投影模式並按重新掃描」，有接收端則隱藏提示。新增測試在舊實作確實為 2 failed（AttributeError: ViewModel 沒有 empty_description），修正後通過。README 主頁截圖已使用實際 GTK snapshot 更新。

## 本機檢查原始輸出

```text
$ .venv/bin/ruff check .
All checks passed!
```

```text
$ .venv/bin/ruff format --check .
26 files already formatted
```

```text
$ .venv/bin/pytest -q
....................................................................ssss [ 70%]
s.............................                                           [100%]
97 passed, 5 skipped in 0.07s
```

```text
$ PYTHONPATH=/usr/lib64/python3.14/site-packages .venv/bin/pytest -q
........................................................................ [ 70%]
..............................                                           [100%]
=============================== warnings summary ===============================
tests/test_gui_widgets.py::test_gui_window_can_be_created_without_host_commands
  /usr/lib64/python3.14/site-packages/gi/overrides/__init__.py:159: PyGIDeprecationWarning: GLib.unix_signal_add_full is deprecated; use GLibUnix.signal_add_full instead
    value = getattr(proxy, attr)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
102 passed, 1 warning in 0.21s
```

以上各 exit code 0。一般 venv 缺少 GI，5 個 widget 測試 skip；載入系統 GI 並允許桌面存取後全數執行。唯一 warning 來自系統 PyGObject 的 deprecated GLib override。所有特權設定與投影仍使用 mock。

`bash -n packaging/build-rpm.sh`：exit 0，無輸出。

## Workflow 語法檢查

actionlint 未安裝，依本次授權使用 YAML 語法檢查替代。實際使用 `/usr/bin/python3` 的 PyYAML `yaml.safe_load` 逐一讀取 `.github/workflows/*.yml`，原始輸出如下：

```text
actionlint: not installed; using YAML syntax fallback
.github/workflows/ci.yml: YAML syntax OK
.github/workflows/release.yml: YAML syntax OK
```

exit 0。這不等同 actionlint 的 GitHub Actions 語義檢查。沒有遠端 repo，因此兩個 workflow 未在 GitHub 執行，也未建立 Release。

CI 設定 Fedora 44、系統 GI／GTK／Adw、Xvfb 和 session D-Bus。Release 的依賴鏈是 lint/test → 建置 RPM（含乾淨容器安裝驗證）→ pack zip → notes/checksums → upload artifact → 驗證 checksum → 建立 draft 並附檔 → 最後才公開。若建置或上傳失敗，不執行公開步驟。zip 直接用指定的 `gnome-extensions pack extension/project2screen@aquilawei.github.io --out-dir dist/`，不依賴 extension 的建置腳本。

`packaging/release-notes.py` 只擷取 CHANGELOG 中匹配的版本段落，缺少或空白時失敗；已測試不會混入 Unreleased 或其他版本。

## 完整 RPM 與擴充套件打包（整合 f6aa6e6 後）

已在 Fedora 44 容器安裝 gnome-shell / unzip，再執行指定的 pack 指令，避開主機 gnome-extensions SIGSEGV。release.yml 直接呼叫同一支 build-rpm.sh，因此 CI 也在 Fedora 44 容器打包 zip，不使用主機 packer。

```bash
packaging/build-rpm.sh > /tmp/p2s-full-build.log 2>&1
```

完整 log 只留在 /tmp，不提交；以下保留關鍵驗證輸出。產物位於忽略的 dist/，版本維持 0.1.0。未修改 extension/、未安裝主機 RPM、未新增 tag 或 push。


```text
$ rpm -qp --requires dist/project2screen-0.1.0-1.fc44.noarch.rpm
/usr/bin/python3
gnome-network-displays
gobject-introspection
gtk4
libadwaita
polkit
python(abi) = 3.14
python3-gobject
rpmlib(CompressedFileNames) <= 3.0.4-1
rpmlib(FileDigests) <= 4.6.0-1
rpmlib(PartialHardlinkSets) <= 4.0.4-1
rpmlib(PayloadFilesHavePrefix) <= 4.0-1
rpmlib(PayloadIsZstd) <= 5.4.18-1
```

```text
$ rpm -qpl dist/project2screen-0.1.0-1.fc44.noarch.rpm | rg gnome-shell/extensions
/usr/share/gnome-shell/extensions/project2screen@aquilawei.github.io
/usr/share/gnome-shell/extensions/project2screen@aquilawei.github.io/extension.js
/usr/share/gnome-shell/extensions/project2screen@aquilawei.github.io/metadata.json
```

```text
$ unzip -l dist/project2screen@aquilawei.github.io.shell-extension.zip
Archive:  dist/project2screen@aquilawei.github.io.shell-extension.zip
  Length      Date    Time    Name
---------  ---------- -----   ----
      309  11-03-2026 20:22   metadata.json
    10030  11-03-2026 20:22   extension.js
---------                     -------
    10339                     2 files
```

完整建置與乾淨容器安裝 exit 0；RPM %check 為 97 passed、5 skipped（容器無 display）。乾淨 Fedora 44 容器 smoke test 原始結尾：

```text
++ p2s --version
+ test 0.1.0 = 0.1.0
+ p2s --version
0.1.0
+ python3 -c 'import project2screen.gui; import project2screen.gui.app'
```

CLI 版本及 GUI（包含 Gtk/Adw）匯入均成功。兩個容器結束後移除，未修改主機套件。

## 剩餘限制

- actionlint 未安裝，僅 YAML 語法檢查通過；沒有遠端 repo，GitHub Actions / Release 沒有實際執行。
- GitHub 網址仍為指定 placeholder https://github.com/AquilaWei/project2screen。
- 容器 smoke test 不等於真實電視投影、快速設定啟用或 pkexec 實機驗收；這些仍由使用者驗收。
