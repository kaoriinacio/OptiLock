"""Windows integration: game running, start with Windows, single instance. / Integração com o Windows."""
from __future__ import annotations

import socket
import subprocess
import sys
import threading
from pathlib import Path

GAME_EXES = ("deadlock.exe", "project8.exe")
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
PORT = 47613


def game_running() -> bool:
    try:
        if sys.platform == "win32":
            out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace",
                                 timeout=15, creationflags=subprocess.CREATE_NO_WINDOW).stdout
        else:
            out = subprocess.run(["ps", "-A", "-o", "args="], capture_output=True, text=True, errors="replace",
                                 timeout=15).stdout
    except (OSError, subprocess.SubprocessError):
        return False  # unknown: the write itself still fails safely if the file is locked
    return any(exe in out.lower() for exe in GAME_EXES)


def autostart_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --tray'
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    script = Path(__file__).resolve().parent.parent / "optilock.pyw"
    return f'"{pythonw}" "{script}" --tray'


def autostart_enabled() -> bool:
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, "OptiLock")
        return True
    except OSError:
        return False


def set_autostart(on: bool) -> None:
    if sys.platform != "win32":
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, "OptiLock", 0, winreg.REG_SZ, autostart_command())
        else:
            try:
                winreg.DeleteValue(k, "OptiLock")
            except FileNotFoundError:
                pass


def single_instance(on_show, port: int = PORT):
    """Returns the listening socket, or None if another OptiLock is open (it is asked to show itself)."""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        srv.bind(("127.0.0.1", port))
        srv.listen()
    except OSError:
        srv.close()
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=2) as c:
                c.sendall(b"optilock:show")
        except OSError:
            pass
        return None

    def serve():
        while True:
            try:
                conn, _ = srv.accept()
                with conn:
                    conn.settimeout(2)
                    if conn.recv(32) == b"optilock:show":
                        on_show()
            except socket.timeout:
                continue
            except OSError:
                return
    threading.Thread(target=serve, daemon=True).start()
    return srv
