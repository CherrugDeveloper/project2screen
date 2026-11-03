"""Read-only Fedora probes and explicit remediation hints."""

import os
import re
from dataclasses import dataclass

from .runner import Result, Runner


@dataclass(frozen=True)
class CheckResult:
    """Carry actionable evidence; empty fixes mean manual investigation is required."""

    name: str
    status: str
    detail: str
    fix_command: str = ""


def supports_p2p(output: str) -> bool:
    """Inspect interface modes only, avoiding false positives in capability text."""
    match = re.search(r"Supported interface modes:\s*\n((?:\s*\*[^\n]*\n?)+)", output)
    return bool(match and re.search(r"\* P2P-(?:client|GO)\b", match[1]))


def has_p2p_device(output: str) -> bool:
    """Recognize nmcli terse TYPE output rather than device names."""
    return "wifi-p2p" in output.splitlines()


def installed(result: Result) -> bool:
    """RPM/Flatpak and gst-inspect success is their authoritative availability signal."""
    return result.returncode == 0 and bool(result.stdout.strip())


def port_allowed(output: str, port: str) -> bool:
    """Accept exact ports and firewalld numeric ranges of the same protocol."""
    number, protocol = port.split("/")
    for token in output.split():
        match = re.fullmatch(r"(\d+)(?:-(\d+))?/" + protocol, token)
        if match and int(match[1]) <= int(number) <= int(match[2] or match[1]):
            return True
    return False


def probe(
    runner: Runner, name: str, args: list[str], predicate, fix: str, failure: str = "FAIL"
) -> CheckResult:
    """Keep command failures visible instead of treating empty output as capability."""
    result = runner.run(args)
    ok = result.returncode == 0 and predicate(result.stdout)
    detail = (result.stdout or result.stderr).strip() or "沒有輸出"
    if ok:
        detail = "檢查通過"
    if "AccessDenied" in detail or "not authorized" in detail:
        return CheckResult(name, "WARN", detail + "；無權讀取，不能判定 P2P 狀態")
    return CheckResult(name, "OK" if ok else failure, detail, "" if ok else fix)


def doctor(runner: Runner, session: str | None = None) -> list[CheckResult]:
    """Collect independent evidence; no probe changes system configuration."""
    checks = [
        probe(runner, "Wi-Fi P2P modes", ["iw", "list"], supports_p2p, "sudo dnf install iw"),
        probe(
            runner,
            "NetworkManager P2P device",
            ["nmcli", "-t", "-f", "TYPE", "device"],
            has_p2p_device,
            "sudo dnf install NetworkManager-wifi wpa_supplicant",
        ),
        probe(
            runner,
            "NetworkManager",
            ["nmcli", "-t", "-f", "STATE", "general"],
            lambda s: (
                s.strip()
                in {"connected", "connected (local only)", "connected (site only)", "disconnected"}
            ),
            "sudo systemctl enable --now NetworkManager",
        ),
        probe(
            runner,
            "wpa_supplicant P2P",
            [
                "gdbus",
                "call",
                "--system",
                "--dest",
                "fi.w1.wpa_supplicant1",
                "--object-path",
                "/fi/w1/wpa_supplicant1",
                "--method",
                "org.freedesktop.DBus.Properties.Get",
                "fi.w1.wpa_supplicant1",
                "Capabilities",
            ],
            lambda s: "p2p" in s.lower(),
            "sudo dnf install wpa_supplicant",
        ),
    ]
    checks.extend(media_checks(runner))
    checks.extend(firewall_checks(runner))
    kind = os.environ.get("XDG_SESSION_TYPE", "") if session is None else session
    checks.append(
        CheckResult(
            "Session",
            "OK" if kind == "wayland" else "WARN",
            kind or "XDG_SESSION_TYPE 未設定；請在桌面工作階段執行",
        )
    )
    checks.append(
        probe(
            runner,
            "ScreenCast portal",
            [
                "gdbus",
                "introspect",
                "--session",
                "--dest",
                "org.freedesktop.portal.Desktop",
                "--object-path",
                "/org/freedesktop/portal/desktop",
            ],
            lambda s: "org.freedesktop.portal.ScreenCast" in s,
            "sudo dnf install xdg-desktop-portal xdg-desktop-portal-gnome",
        )
    )
    return checks


def media_checks(runner: Runner) -> list[CheckResult]:
    """Host codec checks cannot attest codecs inside a Flatpak sandbox."""
    rpm = installed(runner.run(["rpm", "-q", "gnome-network-displays"]))
    flatpak = installed(runner.run(["flatpak", "info", "org.gnome.NetworkDisplays"]))
    checks = [
        CheckResult(
            "GNOME Network Displays",
            "OK" if rpm or flatpak else "FAIL",
            "rpm" if rpm else "Flatpak" if flatpak else "尚未安裝",
            "" if rpm or flatpak else "sudo dnf install gnome-network-displays",
        )
    ]
    for label, elements, packages in [
        (
            "H264 encoder",
            ["x264enc", "openh264enc", "vah264enc", "vaapih264enc"],
            "gstreamer1-plugin-openh264",
        ),
        ("MPEG-TS mux", ["mpegtsmux"], "gstreamer1-plugins-bad-free"),
        ("PipeWire source", ["pipewiresrc"], "pipewire-gstreamer"),
    ]:
        found = [e for e in elements if installed(runner.run(["gst-inspect-1.0", e]))]
        checks.append(
            CheckResult(
                label,
                "OK" if found else "WARN" if flatpak else "FAIL",
                ", ".join(found) or "主機缺少元件；Flatpak 內元件須由 UI 驗證",
                "" if found else f"sudo dnf install {packages}",
            )
        )
    return checks


def firewall_checks(runner: Runner) -> list[CheckResult]:
    """Inspect active default zone and persistence separately; never reload implicitly."""
    # Upstream da8f4de: wfd-server.c:214 (7236), nd-wfd-mice-provider.c:341 (7250).
    checks = []
    for permanent in (False, True):
        args = ["firewall-cmd"] + (["--permanent"] if permanent else [])
        result = runner.run([*args, "--list-ports"])
        for port in ("7236/tcp", "7250/tcp"):
            ok = result.returncode == 0 and port_allowed(result.stdout, port)
            checks.append(
                CheckResult(
                    f"Firewall {'permanent' if permanent else 'runtime'} {port}",
                    "OK" if ok else "WARN",
                    result.stdout.strip() or result.stderr.strip(),
                    "" if ok else "sudo " + " ".join([*args, f"--add-port={port}"]),
                )
            )
    # wfd-client.c queries wfd_client_rtp_ports; sink-selected UDP ports are not fixed.
    checks.append(
        CheckResult(
            "RTP UDP",
            "WARN",
            "RTP/RTCP UDP 埠由接收端協商；無固定可預開埠。請實測防火牆與 P2P zone。",
        )
    )
    return checks
