"""Settings and overrides file saved on this PC. / Configurações e overrides salvos neste PC."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .core import DEFAULT_CONFIG


def app_dir() -> Path:
    base = os.environ.get("APPDATA") if os.name == "nt" else os.path.join(os.path.expanduser("~"), ".config")
    return Path(base or ".") / "OptiLock"


def overrides_file() -> Path:
    return app_dir() / "overrides.gi"


@dataclass
class Settings:
    lang: str = "auto"            # auto | pt | en
    config: str = DEFAULT_CONFIG
    gameinfo: str = ""
    backup: bool = True
    url: str = ""                 # custom config link
    auto: bool = False            # re-apply when the game resets the file
    extra_paths: list = field(default_factory=list)  # mod search paths to bring back after a reset


def load_settings() -> Settings:
    s = Settings()
    try:
        raw = json.loads((app_dir() / "settings.json").read_text(encoding="utf-8"))
    except Exception:
        return s
    if isinstance(raw, dict):
        for key, kind in (("lang", str), ("config", str), ("gameinfo", str), ("backup", bool),
                          ("url", str), ("auto", bool), ("extra_paths", list)):
            if isinstance(raw.get(key), kind):
                setattr(s, key, raw[key])
    return s


def save_settings(s: Settings) -> None:
    try:
        app_dir().mkdir(parents=True, exist_ok=True)
        (app_dir() / "settings.json").write_text(json.dumps(asdict(s), indent=2), encoding="utf-8")
    except OSError:
        pass


def load_overrides() -> str:
    try:
        return overrides_file().read_text(encoding="utf-8-sig")
    except OSError:
        return ""


def save_overrides(text: str) -> Path:
    app_dir().mkdir(parents=True, exist_ok=True)
    overrides_file().write_text(text, encoding="utf-8")
    return overrides_file()
