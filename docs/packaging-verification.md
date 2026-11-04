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
24 files already formatted
```

```text
$ .venv/bin/pytest -q
....................................................................ssss [ 70%]
s.............................                                           [100%]
97 passed, 5 skipped in 0.06s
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
102 passed, 1 warning in 0.22s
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

## RPM 建置

已核准在 sandbox 外使用 rootless Podman 拉取 `registry.fedoraproject.org/fedora:44`。所有 dnf 安裝均在容器內，沒有修改主機系統。spec 使用 [Fedora pyproject-rpm-macros](https://packages.fedoraproject.org/pkgs/pyproject-rpm-macros/pyproject-rpm-macros/)；版本由腳本讀取 pyproject 後以 p2s_version macro 傳入。預設必須整合 extension 才能建置，本次明確使用 --without-extension。

初次嘗試的問題已修正並重跑：

1. 容器沒有 display 時 Gtk.init_check 仍可回傳成功，widget fixture 在 application registration 失敗；現在另外檢查 Gdk.Display.get_default，無 display 時 skip。
2. 關閉弱相依後，pyproject macros 的 pip 缺失；明確安裝 python3-pip。
3. 最小安裝缺少 Cairo typelib；明確加入 gobject-introspection 為 build/runtime dependency，CI 也明確安裝。

最後成功執行：

```bash
packaging/build-rpm.sh --without-extension > /tmp/p2s-rpm-build.log 2>&1
```

exit 0。[完整原始 stdout/stderr](rpm-build-without-extension.txt) 已隨報告保存（包括相依下載、rpmbuild 與乾淨容器安裝）。重要結尾：

```text
Warning: skipped OpenPGP checks for 1 package from repository: @commandline
Complete!
++ p2s --version
+ test 0.1.0 = 0.1.0
+ p2s --version
0.1.0
+ python3 -c 'import project2screen.gui; import project2screen.gui.app'
```

產物為 `dist/project2screen-0.1.0-1.fc44.noarch.rpm`，未提交二進位。spec `%check` 成功，97 個測試通過、5 個無 display 的 widget 測試 skip。清潔容器的 GUI 匯入額外包含 `project2screen.gui.app`，確保 Gtk／Adw／GI 相依也能載入。

`rpm -qlp` 與 `rpm -qp --requires` 檢查確認套件包含兩個 /usr/bin 入口、.desktop、SVG、LICENSE，並有指定的 runtime Requires（另明確加入最小容器需要的 gobject-introspection）。檔案清單節錄：

```text
/usr/bin/p2s
/usr/bin/p2s-gui
/usr/lib/python3.14/site-packages/project2screen-0.1.0.dist-info/licenses/LICENSE
/usr/share/applications/io.github.aquilawei.Project2Screen.desktop
/usr/share/icons/hicolor/scalable/apps/io.github.aquilawei.Project2Screen.svg
/usr/share/licenses/project2screen/LICENSE
```

未指定略過選項時，尚未整合的來源會安全失敗，不產生正式缺件 RPM：

```text
$ packaging/build-rpm.sh
Extension missing; integrate it first or explicitly use --without-extension
exit=1
```

## 剩餘風險與後續

- README 與 spec 的 `https://github.com/AquilaWei/project2screen` 是使用者指定的 placeholder；尚未建立遠端、上傳檔案或公開下載。
- 擴充套件不在工作區，因此本次 RPM 不含 extension；zip 未建置，extension 安裝／啟用也未驗證。PM 整合後須以預設 build-rpm.sh 重新建置，確認整個目錄被安裝並實測 zip。
- GitHub workflow 只有 YAML 語法檢查，沒有 actionlint 或實際 Actions 執行；GitHub 權限、artifact 傳遞與 release 仍待遠端授權後驗證。
- 容器測試不代表 GUI 真實投影、GNOME 快速設定或 pkexec 操作已驗收；不在主機安裝 RPM，也未執行任何主機特權設定。
- 新截圖僅反映空清單提示修正，電視端到端驗收仍由使用者執行。
