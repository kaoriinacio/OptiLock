"""Invented gameinfo.gi for `--demo` (screenshots / trying the interface offline). Not real game data.
gameinfo.gi INVENTADO para o `--demo` (prints / testar sem o jogo). Nada aqui é dado real."""
from __future__ import annotations

import tempfile
from pathlib import Path

_TEMPLATE = '''"GameInfo"
{
\tgame "Deadlock"
\tConVars
\t{
%s\t}
\tFileSystem
\t{
\t\tSearchPaths { Game citadel }
\t}
}
'''


def _make(rows):
    return _TEMPLATE % "".join(f"\t\t{r}\n" for r in rows)


UPSTREAM = _make([
    'fps_max "0"', 'panorama_max_fps "60"', '// r_farz "1"', 'r_size_cull_threshold "0.5"',
    'citadel_unit_status_dpi "4"', 'sc_screen_size_lod_scale_override "1"', 'r_aspectratio 1.78',
    'cl_sample_new_option "1"',
])
CURRENT = _make([
    'fps_max "0"', 'panorama_max_fps "60"', 'r_farz "20000"', 'r_size_cull_threshold "0.7"',
    'citadel_unit_status_dpi "6"', 'sc_screen_size_lod_scale_override "1"', 'r_aspectratio 2.4',
    'cl_old_option "0"',
])
OVERRIDES = "# demo\nfps_max 144\nr_size_cull_threshold 0.7\ncitadel_unit_status_dpi 6\nr_aspectratio 2.4\n// r_farz\n// sc_screen_size_lod_scale_override\n"


def demo_gameinfo() -> Path:
    d = Path(tempfile.mkdtemp(prefix="optilock-demo-")) / "game" / "citadel"
    d.mkdir(parents=True)
    gi = d / "gameinfo.gi"
    gi.write_text(CURRENT, encoding="utf-8")
    (d / "gameinfo.20261201_201500.bak").write_text(CURRENT, encoding="utf-8")
    (d / "gameinfo.20261128_093000.bak").write_text(CURRENT, encoding="utf-8")
    return gi


def fetch(_url: str) -> str:
    return UPSTREAM
