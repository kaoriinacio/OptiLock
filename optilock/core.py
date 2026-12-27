"""OptiLock logic, no interface. Standard library only. / Lógica do OptiLock, sem interface.

It downloads a community gameinfo.gi, re-applies the user's overrides (locked values / forced comments),
validates the result, backs up the current file and writes it.
Baixa um gameinfo.gi da comunidade, reaplica os overrides do usuário, valida, faz backup e grava.

Credits / Créditos: derived from the "gameinfo-updater" script in github.com/Sqooky/OptimizationLock
(by Neb, updated by Bonclide); the configs come from the same repository and their respective authors. See README.
"""
from __future__ import annotations

import difflib
import os
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .i18n import tr

REPO = "Sqooky/OptimizationLock"
RAW = "https://raw.githubusercontent.com/{repo}/{ref}/{path}"
USER_AGENT = "optilock"

# key -> path inside the repo (names shown in the UI come from i18n: cfg.<key>)
CONFIGS = {
    "sqooky": "Sqooky's .gi/gameinfo.gi",
    "performance": "maximumfps or minimum spec config and resources here/gameinfo.gi",
    "boot": "boot's maxium fps config/gameinfo.gi",  # sic: the folder is misspelled upstream
    "kaiz": "kaizuchanerus minimum spec/gameinfo.gi",
    "piggy": "Piggy's config/gameinfo.gi",
    "eskay": "Eskay's config/gameinfo.gi",
    "clean": "clean gameinfo.gi/gameinfo.gi",
}
DEFAULT_CONFIG = "sqooky"

MARK_OPEN = "// ===== OptiLock: added convars (managed block, do not edit) ====="
MARK_CLOSE = "// ===== end OptiLock added convars ====="
LEGACY_OPEN = "// ===== gameinfo-updater added convars"  # blocks left by the old script are cleaned up too
LEGACY_CLOSE = "// ===== end gameinfo-updater added convars ====="
INDENT = "        "

CONVAR_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?P<slashes>//[ \t]*)?(?P<name>\w+)(?P<pad>[ \t]+)"
    r"(?P<value>\"[^\"\n]*\"|\S+)(?P<trail>[ \t]+//[^\n]*)?[ \t]*$"
)


class OptiError(RuntimeError):
    """kind matches an i18n key `err.<kind>`."""

    def __init__(self, kind: str, detail: str = ""):
        super().__init__(f"{kind}: {detail}")
        self.kind, self.detail = kind, detail

    def text(self, lang: str) -> str:
        return tr(lang, f"err.{self.kind}", detail=self.detail)


# ------------------------------------------------------------------ overrides
@dataclass
class Overrides:
    values: dict = field(default_factory=dict)   # name -> value (locked)
    comments: set = field(default_factory=set)   # names forced to be commented out
    warnings: list = field(default_factory=list)  # (line_number, text)

    def __bool__(self):
        return bool(self.values or self.comments)


def parse_overrides(text: str) -> Overrides:
    """`# note` is ignored, `// name` forces a comment, `name value` locks a value."""
    ov = Overrides()
    for n, raw in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if m := re.match(r"^//\s*(\w+)(?:\s+#.*)?$", line):
            ov.comments.add(m[1])
        elif m := re.match(r"^(\w+)\s+(.+)$", line):
            ov.values[m[1]] = re.sub(r"\s+#.*$", "", m[2]).strip()
        else:
            ov.warnings.append((n, raw.rstrip()))
    return ov


FOV_MIN, FOV_MAX = 80, 120


def fov_to_aspect(fov: int) -> str:
    """FOV on the scale of the community config notes (r_aspectratio 1.75 = 80, 2.15 = 90, 2.49 = 100; above
    100 it follows their "0.15 every 5" rule). It is a practical scale, not exact degrees."""
    points = ((80, 1.75), (90, 2.15), (100, 2.49), (120, 3.09))
    fov = min(max(fov, FOV_MIN), FOV_MAX)
    for (a, x), (b, y) in zip(points, points[1:]):
        if fov <= b:
            return f"{x + (y - x) * (fov - a) / (b - a):.2f}"


# Ready-made choices for the Overrides tab. option -> {convar: value}.
PRESETS = {
    "fov": {str(n): {"r_aspectratio": fov_to_aspect(n)} for n in range(FOV_MIN, FOV_MAX + 1)},
    "fps": {v: {"fps_max": v} for v in ("60", "144", "165", "240", "0")},
    "menu_fps": {v: {"panorama_max_fps": v} for v in ("30", "60", "120")},
    "bloom": {"on": {"r_post_bloom": "1", "r_effects_bloom": "1"}, "off": {"r_post_bloom": "0", "r_effects_bloom": "0"}},
    "ssao": {"on": {"r_ssao": "1", "r_ssao_strength": "1.2"}, "off": {"r_ssao": "0", "r_ssao_strength": "0"}},
}


def read_preset(text: str, key: str) -> str:
    """The option the overrides text matches: "" (leave to the config), an option, or "custom"."""
    ov = parse_overrides(text)
    names = {n for values in PRESETS[key].values() for n in values}
    if not names & (set(ov.values) | ov.comments):
        return ""
    for option, values in PRESETS[key].items():
        if all(ov.values.get(n, "").strip('"') == v for n, v in values.items()):
            return option
    return "custom"


def set_preset(text: str, key: str, option: str) -> str:
    """Rewrites only the lines of this preset; "" removes them."""
    names = {n for values in PRESETS[key].values() for n in values}
    kept = [line for line in text.splitlines()
            if not ((m := re.match(r"^\s*(?://\s*)?(\w+)", line)) and m[1] in names)]
    while kept and not kept[-1].strip():
        kept.pop()
    kept += [f"{n} {v}" for n, v in PRESETS[key].get(option, {}).items()]
    return "\n".join(kept) + "\n" if kept else ""


def quote(value: str) -> str:
    return value if value.startswith('"') and value.endswith('"') and len(value) >= 2 else f'"{value}"'


# ------------------------------------------------------------------ gameinfo parsing
def _braces(line: str):
    code = re.sub(r"//[^\n]*", "", line)
    return code.count("{"), code.count("}")


def find_convars_block(lines):
    """(open_line, close_line) of the `ConVars { ... }` block, or (-1, -1)."""
    text = "".join(lines)
    m = re.search(r"\bConVars\b\s*\{", text)
    if not m:
        return -1, -1
    start = text.count("\n", 0, m.end() - 1)
    depth = 0
    for i in range(start, len(lines)):
        o, c = _braces(lines[i])
        depth += o - c
        if depth == 0:
            return start, i
    return -1, -1


def _top_level(body):
    """Yields (index, regex match) for the convar lines that are not inside a sub-block."""
    depth = 0
    for i, line in enumerate(body):
        o, c = _braces(line)
        if depth > 0 or o > c:
            depth += o - c
            continue
        if m := CONVAR_RE.match(line.rstrip("\r\n")):
            yield i, m


def convars(text: str) -> dict:
    """name -> (value, is_commented). Last occurrence wins."""
    lines = text.splitlines(keepends=True)
    a, b = find_convars_block(lines)
    if a < 0:
        return {}
    return {m["name"]: (m["value"], m["slashes"] is not None) for _, m in _top_level(lines[a + 1:b])}


def check_braces(text: str) -> None:
    code = re.sub(r"//[^\n]*", "", text)
    diff = code.count("{") - code.count("}")
    if diff:
        raise OptiError("braces", f"{diff:+d}")


def strip_managed(text: str) -> str:
    for a, b in ((MARK_OPEN, MARK_CLOSE), (LEGACY_OPEN, LEGACY_CLOSE)):
        text = re.sub(r"[ \t]*" + re.escape(a) + r".*?" + re.escape(b) + r"[^\n]*\n?", "", text, flags=re.DOTALL)
    return text


@dataclass
class Applied:
    text: str
    set: list = field(default_factory=list)        # (name, old, new)
    commented: list = field(default_factory=list)  # (name, old_value)
    already: list = field(default_factory=list)    # names already commented
    injected: list = field(default_factory=list)   # (name, value)
    not_found: list = field(default_factory=list)  # names (comment rules with no match)


def apply_overrides(text: str, ov: Overrides) -> Applied:
    text = strip_managed(text)
    eol = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    a, b = find_convars_block(lines)
    if a < 0:
        raise OptiError("no_convars")
    res = Applied(text)
    seen_set, seen_comment = set(), set()
    body = lines[a + 1:b]

    for i, m in _top_level(body):
        name, old, commented = m["name"], m["value"], m["slashes"] is not None
        indent, pad, trail = m["indent"], m["pad"], m["trail"] or ""
        end = "\r\n" if body[i].endswith("\r\n") else "\n"
        if name in ov.values:
            new = quote(ov.values[name])
            body[i] = f"{indent}{name}{pad}{new}{trail}{end}"
            if name not in seen_set and (commented or old != new):
                res.set.append((name, ("//" + old) if commented else old, new))
            seen_set.add(name)
        elif name in ov.comments:
            if commented:
                if name not in seen_comment:
                    res.already.append(name)
            else:
                body[i] = f"{indent}// {name}{pad}{old}{trail}{end}"
                if name not in seen_comment:
                    res.commented.append((name, old))
            seen_comment.add(name)

    missing = [n for n in ov.values if n not in seen_set]
    if missing:
        block = [f"{INDENT}{MARK_OPEN}{eol}"] + [f"{INDENT}{n} {quote(ov.values[n])}{eol}" for n in missing]
        block.append(f"{INDENT}{MARK_CLOSE}{eol}")
        body = block + body
        res.injected = [(n, quote(ov.values[n])) for n in missing]
    res.not_found = sorted(ov.comments - seen_comment - set(ov.values))
    res.text = "".join(lines[:a + 1] + body + lines[b:])
    return res


def diff_convars(old: dict, new: dict, ignore: set) -> dict:
    out = {"added": [], "removed": [], "changed": [], "toggled": []}
    for name, (val, c) in new.items():
        if name in ignore:
            continue
        if name not in old:
            out["added"].append((name, val, c))
        elif old[name][0] != val:
            out["changed"].append((name, old[name][0], val))
        elif old[name][1] != c:
            out["toggled"].append((name, val, old[name][1], c))
    out["removed"] = [(n, v, c) for n, (v, c) in old.items() if n not in ignore and n not in new]
    return out


# ------------------------------------------------------------------ search paths (mods)
APPLIED_MARK = "// OptiLock: applied"  # a game update (or another program) rewriting the file removes it
_MOUNT_RE = re.compile(r'^[ \t]*Game[ \t]+"?([^"\s{}]+)"?[ \t]*(?://.*)?$')


def _search_paths_block(lines):
    text = "".join(lines)
    m = re.search(r"^[ \t]*SearchPaths\s*\{", text, re.MULTILINE)
    if not m:
        return -1, -1
    start = text.count("\n", 0, m.end() - 1)
    depth = 0
    for i in range(start, len(lines)):
        o, c = _braces(lines[i])
        depth += o - c
        if depth == 0:
            return start, i
    return -1, -1


def game_paths(text: str) -> list:
    """Paths of the active `Game` lines in SearchPaths, in order. Mod managers add theirs there."""
    lines = text.splitlines(keepends=True)
    a, b = _search_paths_block(lines)
    if a < 0:
        return []
    return [m[1] for line in lines[a + 1:b] if (m := _MOUNT_RE.match(line.rstrip("\r\n")))]


def add_game_paths(text: str, paths):
    """Adds the missing `Game` paths above citadel/addons (or citadel). Returns (text, added)."""
    present = {p.lower() for p in game_paths(text)}
    missing = [p for p in dict.fromkeys(paths) if p.lower() not in present]
    lines = text.splitlines(keepends=True)
    a, b = _search_paths_block(lines)
    if a < 0 or not missing:
        return text, []
    at = b
    for anchor in ("citadel/addons", "citadel"):
        found = next((i for i in range(a + 1, b) if (m := _MOUNT_RE.match(lines[i].rstrip("\r\n")))
                      and m[1].lower() == anchor), None)
        if found is not None:
            at = found
            break
    eol = "\r\n" if "\r\n" in text else "\n"
    indent = re.match(r"[ \t]*", lines[at])[0] if at < b else INDENT
    lines[at:at] = [f'{indent}Game  "{p}"{eol}' for p in missing]
    return "".join(lines), missing


def is_applied(gi: Path) -> bool:
    return APPLIED_MARK in read(gi)


# ------------------------------------------------------------------ network
def config_url(key: str) -> str:
    if key not in CONFIGS:
        raise OptiError("unknown_config", key)
    return RAW.format(repo=REPO, ref="main", path=urllib.parse.quote(CONFIGS[key], safe="/"))


def to_raw_url(url: str) -> str:
    """Accepts a github.com/.../blob/... or raw.githubusercontent.com link; refuses anything else."""
    u = urllib.parse.urlparse(url.strip())
    if u.scheme != "https":
        raise OptiError("bad_url")
    if u.netloc == "raw.githubusercontent.com":
        return url.strip()
    if u.netloc in ("github.com", "www.github.com"):
        parts = u.path.split("/")
        if len(parts) > 5 and parts[3] == "blob":
            return f"https://raw.githubusercontent.com/{parts[1]}/{parts[2]}/{parts[4]}/{'/'.join(parts[5:])}"
    raise OptiError("bad_url")


def fetch_text(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        raise OptiError("http", str(e.code))
    except urllib.error.URLError as e:
        raise OptiError("network", str(e.reason))
    except OSError as e:
        raise OptiError("network", str(e))
    text = data.decode("utf-8", errors="replace")
    if "ConVars" not in text:  # e.g. an HTML error page
        raise OptiError("not_gameinfo")
    return text


# ------------------------------------------------------------------ files
def _steam_roots():
    roots = []
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
                roots.append(Path(winreg.QueryValueEx(k, "SteamPath")[0]))
        except OSError:
            pass
        for env in ("STEAM_PATH", "STEAMPATH"):
            if os.environ.get(env):
                roots.append(Path(os.environ[env]))
        roots += [Path(r"C:\Program Files (x86)\Steam"), Path(r"C:\Program Files\Steam")]
    else:
        home = Path.home()
        roots += [home / ".steam/steam", home / ".local/share/Steam",
                  home / ".var/app/com.valvesoftware.Steam/.local/share/Steam"]
    return roots


def library_paths(steam_root: Path):
    """Steam libraries on other drives, read from steamapps/libraryfolders.vdf."""
    try:
        text = (steam_root / "steamapps" / "libraryfolders.vdf").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return [Path(p.replace("\\\\", "\\")) for p in re.findall(r'"path"\s+"([^"]+)"', text)]


def detect_gameinfo(roots=None):
    """Looks for Deadlock's gameinfo.gi in Steam (including libraries on other drives)."""
    suffix = Path("steamapps/common/Deadlock/game/citadel/gameinfo.gi")
    seen = []
    for root in (_steam_roots() if roots is None else roots):
        for lib in [root, *library_paths(root)]:
            if lib not in seen:
                seen.append(lib)
                if (lib / suffix).is_file():
                    return lib / suffix
    return None


def read(path) -> str:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        raise OptiError("gameinfo_missing", str(path))


def make_backup(gi: Path, data: bytes | None = None) -> Path:
    gi = Path(gi)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = gi.parent / f"gameinfo.{stamp}.bak"
    n = 1
    while bak.exists():  # two backups in the same second must not overwrite each other
        bak = gi.parent / f"gameinfo.{stamp}_{n}.bak"
        n += 1
    if data is None:
        shutil.copy2(gi, bak)
    else:
        bak.write_bytes(data)
    return bak


def list_backups(gi: Path):
    return sorted(Path(gi).parent.glob("gameinfo.*.bak"), key=lambda p: p.stat().st_mtime, reverse=True)


def write_atomic(path: Path, text: str) -> None:
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(text, encoding="utf-8", newline="")
        os.replace(tmp, path)
    except PermissionError:
        tmp.unlink(missing_ok=True)
        raise OptiError("locked", str(path))


def restore(gi: Path, backup: Path | None = None) -> Path:
    """Restores `backup` (default: the newest) over gi, backing up the current file first."""
    gi = Path(gi)
    if backup is None:
        found = list_backups(gi)
        if not found:
            raise OptiError("no_backup", str(gi.parent))
        backup = found[0]
    if gi.is_file():
        make_backup(gi)
    try:
        shutil.copy2(backup, gi)
    except PermissionError:
        raise OptiError("locked", str(gi))
    return Path(backup)


# ------------------------------------------------------------------ update
@dataclass
class Report:
    source: str
    target: str
    upstream: dict
    applied: Applied
    overrides: Overrides
    diff: str = ""
    written: bool = False
    backup: Path | None = None
    kept_paths: list = field(default_factory=list)   # search paths carried over into the new file
    extra_paths: list = field(default_factory=list)  # same, to remember for the next game update


def run_update(gi: Path, upstream: str, ov: Overrides, *, source: str = "", dry_run=False, backup=True,
               want_diff=False, remembered_paths=()) -> Report:
    """Builds the new gameinfo.gi (config + overrides), validates it and (unless dry_run) writes it."""
    gi = Path(gi)
    current = gi.read_text(encoding="utf-8", errors="replace") if gi.is_file() else ""
    modified = apply_overrides(upstream, ov) if ov else Applied(upstream)
    # A file we wrote is the truth about the user's mods; a reset one has lost them, so use what we remember.
    mine = game_paths(current)
    if APPLIED_MARK not in current:
        mine += list(remembered_paths)
    modified.text, kept = add_game_paths(modified.text, mine)
    eol = "\r\n" if "\r\n" in modified.text else "\n"
    modified.text = modified.text.rstrip("\r\n") + eol + APPLIED_MARK + eol
    check_braces(modified.text)
    ignore = set(ov.values) | ov.comments
    rep = Report(source, str(gi), diff_convars(convars(current), convars(upstream), ignore), modified, ov,
                 kept_paths=kept, extra_paths=kept)
    if want_diff:
        rep.diff = "".join(difflib.unified_diff(current.splitlines(keepends=True), modified.text.splitlines(keepends=True),
                                                fromfile=str(gi), tofile=source or "new", n=3))
    if dry_run:
        return rep
    before = gi.read_bytes() if gi.is_file() else None
    if backup and before is not None:
        rep.backup = make_backup(gi, before)  # saved first: a failed backup must not leave the old file lost
    write_atomic(gi, modified.text)
    rep.written = True
    return rep


def render_report(rep: Report, lang: str = "en") -> str:
    t = lambda k, **kw: tr(lang, k, **kw)  # noqa: E731
    out = []
    if rep.source:
        out.append(f"{t('r.source')}: {rep.source}")
    out.append(f"{t('r.target')}: {rep.target}")
    for n, text in rep.overrides.warnings:
        out.append("! " + t("r.warn_line", n=n, text=text))
    for name in sorted(set(rep.overrides.values) & rep.overrides.comments):
        out.append("! " + t("r.warn_both", name=name))

    up = rep.upstream
    out += ["", f"── {t('r.upstream')}"]
    if not any(up.values()):
        out.append("  " + t("r.up_none"))
    for key, label in (("added", "r.up_added"), ("removed", "r.up_removed")):
        if up[key]:
            out.append(f"  {t(label)}:")
            out += [f"    {'// ' if c else ''}{n}  {v}" for n, v, c in up[key]]
    if up["changed"]:
        out.append(f"  {t('r.up_changed')}:")
        out += [f"    {n}  {o} → {v}" for n, o, v in up["changed"]]
    if up["toggled"]:
        out.append(f"  {t('r.up_toggled')}:")
        out += [f"    {n}  {v}  ({'//' if a else 'on'} → {'//' if b else 'on'})" for n, v, a, b in up["toggled"]]

    ap = rep.applied
    out += ["", f"── {t('r.overrides')}"]
    if not (ap.set or ap.injected or ap.commented or ap.already or ap.not_found):
        out.append("  " + t("r.ov_none"))
    if ap.set:
        out.append(f"  {t('r.set')}:")
        out += [f"    {n}  {o} → {v}" for n, o, v in ap.set]
    if ap.injected:
        out.append(f"  {t('r.injected')}:")
        out += [f"    {n}  {v}" for n, v in ap.injected]
    if ap.commented:
        out.append(f"  {t('r.commented')}:")
        out += [f"    {n}  {v}" for n, v in ap.commented]
    if ap.already:
        out.append(f"  {t('r.already')}: " + ", ".join(sorted(ap.already)))
    if ap.not_found:
        out.append(f"  {t('r.not_found')}: " + ", ".join(ap.not_found))

    if rep.kept_paths:
        out += ["", f"── {t('r.paths')}: " + ", ".join(rep.kept_paths)]
    if rep.diff:
        out += ["", f"── {t('r.diff')}", rep.diff.rstrip("\n")]
    out.append("")
    if rep.written:
        out.append("✔ " + t("r.written", path=rep.target))
        out.append(t("r.backup", path=rep.backup) if rep.backup else t("r.no_backup"))
    else:
        out.append(t("r.dry"))
    return "\n".join(out) + "\n"
