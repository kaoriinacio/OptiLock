#!/usr/bin/env python3
"""
OptiLock - keeps Deadlock's gameinfo.gi on a community optimization config, re-applying your own settings.
OptiLock - mantém o gameinfo.gi do Deadlock numa config de otimização da comunidade, reaplicando os seus ajustes.

NOTICE / AVISO
    This project was developed with the help of AI (Claude, by Anthropic).
    Este projeto foi desenvolvido com a ajuda de IA (Claude, da Anthropic).

Install / Instalar:  pip install -r requirements.txt
Run / Rodar:         double-click optilock.pyw  (or: pythonw optilock.pyw)
Flags:               --demo (sample files, writes nothing real)   --lang pt|en
                     --tray (start hidden, next to the clock)
"""
import sys

from optilock import config, demo, system
from optilock.gui import App


def main():
    args = sys.argv[1:]
    settings = config.load_settings()
    if "--lang" in args and args.index("--lang") + 1 < len(args) and args[args.index("--lang") + 1] in ("pt", "en"):
        settings.lang = args[args.index("--lang") + 1]
    if "--demo" in args:
        settings.gameinfo = str(demo.demo_gameinfo())
        App(settings, fetch=demo.fetch, demo=True).mainloop()
        return
    app = None
    lock = system.single_instance(lambda: app and app.q.put((app.show, ())))
    if lock is None:
        return  # already open
    app = App(settings)
    if settings.auto:
        app._start_tray()
    if "--tray" in args:
        app.after(0, app.start_hidden)
    app.mainloop()


if __name__ == "__main__":
    main()
