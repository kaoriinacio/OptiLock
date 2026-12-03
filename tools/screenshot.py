"""Regenerates docs/screenshot-*.png using --demo data (needs a display; e.g. xvfb on Linux).
Regera os prints em docs/screenshot-*.png com dados de exemplo (precisa de display)."""
import sys
import time
from pathlib import Path

from PIL import ImageGrab

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from optilock import config  # noqa: E402
from optilock import demo  # noqa: E402
from optilock.gui import App  # noqa: E402


def pump(app, seconds):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.02)


for lang in ("pt", "en"):
    app = App(config.Settings(lang=lang, gameinfo=str(demo.demo_gameinfo())), fetch=demo.fetch, demo=True)
    app.geometry("980x820+0+0")
    pump(app, 1.0)
    app.dry.set(True)
    app.update_now()
    pump(app, 1.5)
    app.logbox.see('1.0')
    pump(app, 0.3)
    x, y, w, h = app.winfo_rootx(), app.winfo_rooty(), app.winfo_width(), app.winfo_height()
    ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(ROOT / "docs" / f"screenshot-{lang}.png")
    app.destroy()
    print("saved", lang, w, h)
