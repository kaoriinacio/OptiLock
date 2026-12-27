"""Window (customtkinter). / Janela (customtkinter)."""
from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import config, core, system
from .i18n import detect_lang, tr

BG, CARD, CARD2, HOVER, BORDER = "#060a12", "#0c121d", "#111a2a", "#17233a", "#1a2538"
TEXT, MUTED = "#e6edf7", "#7b8798"
ACCENT, ACCENT_HI, DANGER, OK, WARN = "#19d3a2", "#4be3ba", "#ff5d6c", "#3ddc97", "#f5a524"
ON_ACCENT = "#04130e"
WATCH_MS = 15_000
TAB_ON = "#14876c"
FONT = "Segoe UI"


def font(size=13, bold=False, mono=False):
    return ctk.CTkFont(family="Consolas" if mono else FONT, size=size, weight="bold" if bold else "normal")


class App(ctk.CTk):
    def __init__(self, settings: config.Settings, fetch=core.fetch_text, demo=False):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.s, self.fetch, self.demo = settings, fetch, demo
        self.lang = settings.lang if settings.lang in ("pt", "en") else detect_lang()
        self.q: queue.Queue = queue.Queue()
        self.busy = False
        self.tray = None
        self.watch_state = ""  # last thing reported by the watcher, so the log is not repeated every 15 s
        self.retry_at = 0.0
        self.selected_backup: Path | None = None
        self.title("OptiLock")
        self.geometry("980x820")
        self.minsize(820, 700)
        self.configure(fg_color=BG)
        if not settings.gameinfo:
            found = core.detect_gameinfo()
            settings.gameinfo = str(found) if found else ""
        self._build()
        self.after(100, self._pump)
        self.after(3000, self._watch)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def t(self, key, **kw):
        return tr(self.lang, key, **kw)

    # ------------------------------------------------------------------ layout
    def _button(self, parent, text, cmd, primary=False, width=None):
        return ctk.CTkButton(parent, text=text, command=cmd, height=34, width=width or 120,
                             font=font(12, primary), fg_color=ACCENT if primary else CARD2,
                             hover_color=ACCENT_HI if primary else HOVER, text_color=ON_ACCENT if primary else TEXT,
                             border_width=0 if primary else 1, border_color=BORDER)

    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0, height=64)
        head.grid(row=0, column=0, sticky="ew")
        head.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(head, text="OL", width=38, height=38, corner_radius=10, fg_color=ACCENT, text_color=ON_ACCENT,
                     font=font(15, True)).grid(row=0, column=0, rowspan=2, padx=(18, 12), pady=13)
        ctk.CTkLabel(head, text="OptiLock", font=font(17, True), text_color=TEXT, anchor="w") \
            .grid(row=0, column=1, sticky="sw", pady=(12, 0))
        sub = self.t("app.sub") + (("   ·   " + self.t("demo")) if self.demo else "")
        ctk.CTkLabel(head, text=sub, font=font(11), text_color=WARN if self.demo else MUTED, anchor="w") \
            .grid(row=1, column=1, sticky="nw", pady=(0, 12))
        self.lang_menu = ctk.CTkSegmentedButton(head, values=["PT", "EN"], width=90, command=self.set_lang,
                                                selected_color=ACCENT, selected_hover_color=ACCENT_HI,
                                                text_color=TEXT, fg_color=CARD2, unselected_color=CARD2)
        self.lang_menu.set(self.lang.upper())
        self.lang_menu.grid(row=0, column=2, rowspan=2, padx=18)

        self.tabs = ctk.CTkTabview(self, fg_color=CARD, segmented_button_selected_color=TAB_ON,
                                   segmented_button_selected_hover_color=TAB_ON,
                                   segmented_button_unselected_color=CARD2, segmented_button_fg_color=CARD2,
                                   text_color=TEXT, border_width=1, border_color=BORDER, corner_radius=12)
        self.tabs.grid(row=1, column=0, sticky="nsew", padx=16, pady=(12, 0))
        names = [self.t("tab.update"), self.t("tab.overrides"), self.t("tab.backups")]
        for n in names:
            self.tabs.add(n)
        self._tab_update(self.tabs.tab(names[0]))
        self._tab_overrides(self.tabs.tab(names[1]))
        self._tab_backups(self.tabs.tab(names[2]))

        logbar = ctk.CTkFrame(self, fg_color="transparent")
        logbar.grid(row=2, column=0, sticky="ew", padx=16, pady=(10, 0))
        logbar.grid_columnconfigure(0, weight=1)
        self.status = ctk.CTkLabel(logbar, text=self.t("done"), anchor="w", font=font(11), text_color=MUTED)
        self.status.grid(row=0, column=0, sticky="w")
        ctk.CTkButton(logbar, text=self.t("btn.clear"), width=90, height=24, font=font(11), fg_color="transparent",
                      hover_color=HOVER, text_color=MUTED, command=lambda: self.log(clear=True)).grid(row=0, column=1)
        self.logbox = ctk.CTkTextbox(self, height=240, fg_color=CARD, border_width=1, border_color=BORDER,
                                     text_color=TEXT, font=font(12, mono=True), corner_radius=10)
        self.logbox.grid(row=3, column=0, sticky="ew", padx=16, pady=(4, 16))
        self.logbox.configure(state="disabled")

    def _tab_update(self, f):
        f.grid_columnconfigure(1, weight=1)
        cfg_names = {k: self.t(f"cfg.{k}") for k in core.CONFIGS}
        self.cfg_names = cfg_names
        custom = self.t("src.custom")
        ctk.CTkLabel(f, text=self.t("src"), font=font(12, True), text_color=TEXT).grid(row=0, column=0, sticky="w", pady=(6, 4))
        self.cfg_menu = ctk.CTkOptionMenu(f, values=[*cfg_names.values(), custom], command=self._cfg_changed, width=330,
                                          fg_color=CARD2, button_color=HOVER, button_hover_color=BORDER)
        self.cfg_menu.set(cfg_names.get(self.s.config, custom if self.s.config == "custom" else cfg_names["sqooky"]))
        self.cfg_menu.grid(row=0, column=1, sticky="w", padx=12)
        self.url = ctk.CTkEntry(f, placeholder_text=self.t("src.url"), height=34, fg_color=CARD2, border_color=BORDER)
        self.url.grid(row=1, column=1, sticky="ew", padx=12, pady=(0, 6))
        self._cfg_changed(self.cfg_menu.get())

        ctk.CTkLabel(f, text=self.t("gi"), font=font(12, True), text_color=TEXT).grid(row=2, column=0, sticky="w", pady=(10, 4))
        self.gi = ctk.CTkEntry(f, height=34, fg_color=CARD2, border_color=BORDER)
        self.gi.insert(0, self.s.gameinfo)
        self.gi.grid(row=2, column=1, sticky="ew", padx=12, pady=(10, 4))
        row = ctk.CTkFrame(f, fg_color="transparent")
        row.grid(row=3, column=1, sticky="w", padx=12)
        self._button(row, self.t("browse"), self.browse, width=100).pack(side="left", padx=(0, 8))
        self._button(row, self.t("detect"), self.detect, width=100).pack(side="left")

        self.dry = ctk.BooleanVar(value=False)
        self.show_diff = ctk.BooleanVar(value=False)
        self.backup = ctk.BooleanVar(value=self.s.backup)
        opts = ctk.CTkFrame(f, fg_color="transparent")
        opts.grid(row=4, column=1, sticky="w", padx=12, pady=(14, 4))
        for text, var in (("opt.dry", self.dry), ("opt.diff", self.show_diff), ("opt.backup", self.backup)):
            ctk.CTkCheckBox(opts, text=self.t(text), variable=var, font=font(12), text_color=TEXT, fg_color=ACCENT,
                            hover_color=ACCENT_HI, border_color=BORDER, checkmark_color=ON_ACCENT).pack(anchor="w", pady=3)
        self.go = self._button(f, self.t("btn.update"), self.update_now, primary=True, width=190)
        self.go.grid(row=5, column=1, sticky="w", padx=12, pady=(12, 4))
        if self.s.url:
            state = self.url.cget("state")
            self.url.configure(state="normal")
            self.url.insert(0, self.s.url)
            self.url.configure(state=state)
        self.auto = ctk.BooleanVar(value=self.s.auto)
        self.boot = ctk.BooleanVar(value=system.autostart_enabled())
        extra = ctk.CTkFrame(f, fg_color="transparent")
        extra.grid(row=6, column=1, sticky="w", padx=12, pady=(10, 4))
        boxes = [("opt.auto", self.auto, self.toggle_auto)]
        if sys.platform == "win32":
            boxes.append(("opt.boot", self.boot, self.toggle_boot))
        for text, var, cmd in boxes:
            ctk.CTkCheckBox(extra, text=self.t(text), variable=var, command=cmd, font=font(12), text_color=TEXT,
                            fg_color=ACCENT, hover_color=ACCENT_HI, border_color=BORDER, checkmark_color=ON_ACCENT,
                            state="disabled" if self.demo else "normal").pack(anchor="w", pady=3)

    def _tab_overrides(self, f):
        f.grid_columnconfigure(0, weight=1)
        f.grid_rowconfigure(2, weight=1)
        self._presets(f)
        ctk.CTkLabel(f, text=self.t("ov.help"), font=font(11, mono=True), text_color=MUTED, justify="left", anchor="w") \
            .grid(row=1, column=0, sticky="w", pady=(4, 6))
        self.ov = ctk.CTkTextbox(f, fg_color=CARD2, border_width=1, border_color=BORDER, text_color=TEXT,
                                 font=font(12, mono=True), wrap="none", corner_radius=8)
        self.ov.grid(row=2, column=0, sticky="nsew")
        self.ov.insert("1.0", config.load_overrides() or (core_demo_overrides() if self.demo else self.t("example")))
        row = ctk.CTkFrame(f, fg_color="transparent")
        row.grid(row=3, column=0, sticky="w", pady=(8, 0))
        self._button(row, self.t("ov.apply"), self.save_and_apply, primary=True, width=150).pack(side="left", padx=(0, 8))
        self._button(row, self.t("ov.save"), self.save_overrides, width=140).pack(side="left", padx=(0, 8))
        self._button(row, self.t("ov.example"), self.insert_example, width=140) \
            .pack(side="left", padx=(0, 8))
        self._button(row, self.t("ov.open"), lambda: self.open_folder(config.app_dir()), width=120).pack(side="left")
        self.ov.bind("<KeyRelease>", lambda _e: self.sync_presets())
        self.sync_presets()

    def _presets(self, f):
        box = ctk.CTkFrame(f, fg_color="transparent")
        box.grid(row=0, column=0, sticky="w", pady=(4, 6))
        self.preset_menus = {}
        for i, (key, options) in enumerate(core.PRESETS.items()):
            row, col = divmod(i, 3)
            ctk.CTkLabel(box, text=self.t(f"pre.{key}"), font=font(12, True), text_color=TEXT) \
                .grid(row=row, column=col * 2, sticky="w", padx=(0, 8), pady=3)
            labels = {"": self.t("pre.config"), **{o: self.preset_label(o) for o in options}}
            pick = lambda label, k=key: self.pick_preset(k, label)  # noqa: E731
            if key == "fov":  # any number can be typed; the list only has shortcuts
                menu = ctk.CTkComboBox(box, values=[self.t("pre.config"), "80", "90", "100", "110", "120"], width=150,
                                       fg_color=CARD2, border_color=BORDER, button_color=HOVER,
                                       button_hover_color=BORDER, command=pick)
                for event in ("<Return>", "<FocusOut>"):
                    menu.bind(event, lambda _e: self.type_fov())
            else:
                menu = ctk.CTkOptionMenu(box, values=list(labels.values()), width=150, fg_color=CARD2,
                                         button_color=HOVER, button_hover_color=BORDER, command=pick)
            menu.grid(row=row, column=col * 2 + 1, sticky="w", padx=(0, 18), pady=3)
            self.preset_menus[key] = (menu, labels)

    def preset_label(self, option):
        return self.t(f"pre.{option}") if option in ("on", "off", "0") else option

    def pick_preset(self, key, label):
        option = next(o for o, text in self.preset_menus[key][1].items() if text == label)
        text = core.set_preset(self.ov.get("1.0", "end"), key, option)
        self.ov.delete("1.0", "end")
        self.ov.insert("1.0", text)

    def type_fov(self):
        menu, labels = self.preset_menus["fov"]
        typed = menu.get().strip()
        if typed.isdigit():
            self.pick_preset("fov", str(min(max(int(typed), core.FOV_MIN), core.FOV_MAX)))
        elif typed == self.t("pre.config"):
            self.pick_preset("fov", typed)
        self.sync_presets()  # shows what was really applied (out of range is clamped, garbage is dropped)

    def sync_presets(self):
        text = self.ov.get("1.0", "end")
        for key, (menu, labels) in self.preset_menus.items():
            option = core.read_preset(text, key)
            menu.set(labels.get(option, self.t("pre.custom")))

    def save_and_apply(self):
        self.type_fov()  # a number typed without pressing Enter counts too
        self.save_overrides()
        self.update_now()

    def _tab_backups(self, f):
        f.grid_columnconfigure(0, weight=1)
        f.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(f, text=self.t("bk.title"), font=font(12, True), text_color=TEXT).grid(row=0, column=0, sticky="w", pady=(4, 6))
        self.bk_list = ctk.CTkScrollableFrame(f, fg_color=CARD2, corner_radius=8)
        self.bk_list.grid(row=1, column=0, sticky="nsew")
        row = ctk.CTkFrame(f, fg_color="transparent")
        row.grid(row=2, column=0, sticky="w", pady=(8, 0))
        self._button(row, self.t("bk.create"), self.make_backup, width=170).pack(side="left", padx=(0, 8))
        self._button(row, self.t("bk.restore"), self.restore_selected, primary=True, width=190).pack(side="left")
        self.fill_backups()

    # ------------------------------------------------------------------ helpers
    def set_lang(self, value):
        self.s.lang = value.lower()
        self.lang = self.s.lang
        self.s.config, self.s.gameinfo = self._config_key(), self.gi.get().strip()
        self.s.backup = self.backup.get()
        overrides = self.ov.get("1.0", "end")
        for w in self.winfo_children():
            w.destroy()
        self._build()
        self.ov.delete("1.0", "end")
        self.ov.insert("1.0", overrides.rstrip("\n") + "\n")
        self.sync_presets()
        config.save_settings(self.s)
        if self.tray:  # rebuild the tray menu in the new language
            self.tray.stop()
            self.tray = None
            self._start_tray()

    def _config_key(self):
        label = self.cfg_menu.get()
        return next((k for k, v in self.cfg_names.items() if v == label), "custom")

    def _cfg_changed(self, label):
        custom = label == self.t("src.custom")
        self.url.configure(state="normal" if custom else "disabled")

    def log(self, text="", clear=False):
        self.logbox.configure(state="normal")
        if clear:
            self.logbox.delete("1.0", "end")
        if text:
            self.logbox.insert("end", text)
            self.logbox.see("end")
        self.logbox.configure(state="disabled")

    def say(self, text, color=MUTED):
        self.status.configure(text=text, text_color=color)

    def fail(self, e):
        msg = e.text(self.lang) if isinstance(e, core.OptiError) else self.t("err.generic", detail=e)
        self.log(f"✖ {msg}\n")
        self.say(msg, DANGER)

    def _pump(self):
        try:
            while True:
                fn, args = self.q.get_nowait()
                fn(*args)
        except queue.Empty:
            pass
        self.after(100, self._pump)

    def work(self, job, done):
        """Runs `job` off the interface thread; `done(result)` runs back on it."""
        if self.busy:
            return
        self.busy = True
        self.say(self.t("busy"), WARN)

        def run():
            try:
                res, exc = job(), None
            except Exception as e:
                res, exc = None, e
            self.q.put((self._finish, (done, res, exc)))
        threading.Thread(target=run, daemon=True).start()

    def _finish(self, done, res, exc):
        self.busy = False
        if exc:
            return self.fail(exc)
        self.say(self.t("done"), OK)
        done(res)

    def gi_path(self) -> Path:
        value = self.gi.get().strip().strip('"')
        if not value:
            raise core.OptiError("no_gameinfo")
        self.s.gameinfo = value
        config.save_settings(self.s)
        return Path(value)

    def open_folder(self, path):
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(path)  # noqa: S606
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except OSError:
            pass

    # ------------------------------------------------------------------ actions
    def browse(self):
        p = filedialog.askopenfilename(title="gameinfo.gi", filetypes=[("gameinfo.gi", "gameinfo.gi"), ("*", "*.*")])
        if p:
            self.gi.delete(0, "end")
            self.gi.insert(0, p)
            self.fill_backups()

    def detect(self):
        found = core.detect_gameinfo()
        if found:
            self.gi.delete(0, "end")
            self.gi.insert(0, str(found))
            self.log("✔ " + self.t("detected", path=found) + "\n")
            self.fill_backups()
        else:
            self.log("✖ " + self.t("not_detected") + "\n")

    def insert_example(self):
        self.ov.insert("end", "\n" + self.t("example"))
        self.sync_presets()

    def save_overrides(self):
        if self.preset_menus["fov"][0].get().strip().isdigit():
            self.type_fov()
        path = config.save_overrides(self.ov.get("1.0", "end"))
        self.log("✔ " + self.t("ov.saved", path=path) + "\n")

    def update_now(self):
        try:
            gi = self.gi_path()
            key = self._config_key()
            url = core.to_raw_url(self.url.get()) if key == "custom" else core.config_url(key)
        except core.OptiError as e:
            return self.fail(e)
        dry, want_diff, backup = self.dry.get(), self.show_diff.get(), self.backup.get()
        if not dry and not messagebox.askyesno("OptiLock", self.t("confirm")):
            return
        self.s.config, self.s.backup = key, backup
        self.s.url = self.url.get().strip() if key == "custom" else ""
        config.save_settings(self.s)
        remembered = list(self.s.extra_paths)
        overrides = core.parse_overrides(self.ov.get("1.0", "end"))
        self.log("\n" + "─" * 60 + "\n")

        def job():
            text = self.fetch(url)
            if not dry and system.game_running():
                raise core.OptiError("game_running")
            return core.run_update(gi, text, overrides, source=url, dry_run=dry, backup=backup, want_diff=want_diff,
                                   remembered_paths=remembered)

        def done(rep):
            if rep.written:
                self.s.extra_paths = rep.extra_paths
                config.save_settings(self.s)
            self.log(core.render_report(rep, self.lang))
            self.fill_backups()
        self.work(job, done)

    def fill_backups(self):
        for w in self.bk_list.winfo_children():
            w.destroy()
        self.selected_backup = None
        value = self.gi.get().strip().strip('"') if hasattr(self, "gi") else self.s.gameinfo
        try:
            files = core.list_backups(Path(value)) if value and Path(value).parent.is_dir() else []
        except OSError:
            files = []
        if not files:
            ctk.CTkLabel(self.bk_list, text=self.t("bk.none"), text_color=MUTED, font=font(12)).pack(anchor="w", padx=8, pady=8)
        self.bk_buttons = {}
        for p in files:
            b = ctk.CTkButton(self.bk_list, text=f"{p.name}      {p.stat().st_size // 1024} KB", anchor="w", height=34,
                              fg_color="transparent", hover_color=HOVER, text_color=TEXT, font=font(12, mono=True),
                              command=lambda p=p: self.pick_backup(p))
            b.pack(fill="x", pady=1)
            self.bk_buttons[p] = b

    def pick_backup(self, path):
        self.selected_backup = path
        for p, b in self.bk_buttons.items():
            b.configure(fg_color=CARD if p == path else "transparent")

    def make_backup(self):
        try:
            gi = self.gi_path()
            if not gi.is_file():
                raise core.OptiError("gameinfo_missing", str(gi))
        except core.OptiError as e:
            return self.fail(e)
        self.work(lambda: core.make_backup(gi), lambda bak: (self.log("✔ " + self.t("bk.created", path=bak) + "\n"),
                                                              self.fill_backups()))

    def restore_selected(self):
        if not self.selected_backup:
            return self.say(self.t("bk.pick"), WARN)
        try:
            gi = self.gi_path()
        except core.OptiError as e:
            return self.fail(e)
        bak = self.selected_backup
        if not messagebox.askyesno("OptiLock", self.t("bk.confirm", name=bak.name)):
            return
        def done(src):
            self.log("✔ " + self.t("r.restored", src=src.name, dst=gi) + "\n")
            if self.auto.get():  # otherwise the watcher would undo the restore right away
                self.auto.set(False)
                self.toggle_auto()
                self.log(self.t("auto.off_restore") + "\n")
            self.fill_backups()

        def job():
            if system.game_running():
                raise core.OptiError("game_running")
            return core.restore(gi, bak)
        self.work(job, done)

    # ------------------------------------------------------------------ auto re-apply and tray
    def toggle_auto(self):
        self.s.auto = self.auto.get()
        self.watch_state, self.retry_at = "", 0.0
        config.save_settings(self.s)
        if self.s.auto:
            self._start_tray()
            self.log(self.t("auto.on") + "\n")

    def toggle_boot(self):
        try:
            system.set_autostart(self.boot.get())
        except OSError as e:
            self.boot.set(system.autostart_enabled())
            self.fail(e)

    def _watch(self):
        try:
            self._check_reset()
        finally:
            self.after(WATCH_MS, self._watch)

    def _check_reset(self):
        if self.demo or self.busy or not self.s.auto or time.time() < self.retry_at:
            return
        gi = Path(self.s.gameinfo)
        try:
            # skip files changed seconds ago: Steam may still be writing the update
            if not gi.is_file() or time.time() - gi.stat().st_mtime < 20 or core.is_applied(gi):
                return
            key = self.s.config
            url = core.to_raw_url(self.s.url) if key == "custom" else core.config_url(key)
        except (OSError, core.OptiError) as e:
            self.retry_at = time.time() + 300
            return self.fail(e)
        overrides = core.parse_overrides(config.load_overrides())
        backup, remembered = self.s.backup, list(self.s.extra_paths)

        def job():
            if system.game_running():
                return None
            text = self.fetch(url)
            return core.run_update(gi, text, overrides, source=url, backup=backup, remembered_paths=remembered)

        def done(rep):
            if rep is None:
                if self.watch_state != "game":
                    self.log(self.t("auto.wait_game") + "\n")
                self.watch_state = "game"
                return
            self.watch_state = ""
            self.s.extra_paths = rep.extra_paths
            config.save_settings(self.s)
            self.log("\n" + self.t("auto.applied") + "\n" + core.render_report(rep, self.lang))
            self.fill_backups()
            if self.tray:
                self.tray.notify(self.t("auto.applied"), "OptiLock")

        self.retry_at = time.time() + 60  # also the pause after a network or write error
        self.work(job, done)

    def _start_tray(self) -> bool:
        if self.tray:
            return True
        try:
            import pystray
            from PIL import Image, ImageDraw
            img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((2, 2, 61, 61), radius=14, fill=ACCENT)
            d.ellipse((16, 16, 47, 47), outline=ON_ACCENT, width=7)
            # tray callbacks run on another thread: hand them to the window through the queue
            menu = pystray.Menu(
                pystray.MenuItem(self.t("tray.open"), lambda: self.q.put((self.show, ())), default=True),
                pystray.MenuItem(self.t("tray.quit"), lambda: self.q.put((self.quit_app, ()))))
            self.tray = pystray.Icon("OptiLock", img, "OptiLock", menu)
            self.tray.run_detached()
        except Exception as e:  # no tray on this system: the window simply stays a normal window
            self.tray = None
            self.fail(e)
        return self.tray is not None

    def show(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def start_hidden(self):
        if self.s.auto and self._start_tray():
            self.withdraw()
        else:
            self.iconify()

    def close(self):
        if self.s.auto and not self.demo and self._start_tray():
            self.withdraw()
        else:
            self.quit_app()

    def quit_app(self):
        if self.tray:
            self.tray.stop()
            self.tray = None
        self.destroy()


def core_demo_overrides() -> str:
    from .demo import OVERRIDES
    return OVERRIDES
