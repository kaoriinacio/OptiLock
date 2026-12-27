"""Offline tests. Run: python -m unittest discover -s tests -t .
Testes offline. Rodar: python -m unittest discover -s tests -t ."""
import io
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from optilock import core, i18n
from optilock.core import OptiError

UPSTREAM = '''"GameInfo"
{
\tgame "Deadlock"
\tConVars
\t{
\t\tfps_max "0"
\t\t// r_farz "1"
\t\tr_size_cull_threshold 0.5 // keep an eye on this
\t\tcitadel_unit_status_dpi "4"
\t\tsub
\t\t{
\t\t\tfps_max 999
\t\t}
\t}
\tFileSystem
\t{
\t\tSearchPaths { Game citadel }
\t}
}
'''


def ov(text):
    return core.parse_overrides(text)


class Overrides(unittest.TestCase):
    def test_parse(self):
        o = ov('﻿# note\nfps_max 144 # inline\n// r_farz\n// r_x # why\nname "quoted value"\nbroken\n')
        self.assertEqual(o.values, {"fps_max": "144", "name": '"quoted value"'})
        self.assertEqual(o.comments, {"r_farz", "r_x"})
        self.assertEqual(o.warnings, [(6, "broken")])

    def test_quote(self):
        self.assertEqual((core.quote('1'), core.quote('"1"')), ('"1"', '"1"'))


class Apply(unittest.TestCase):
    def test_lock_comment_inject(self):
        r = core.apply_overrides(UPSTREAM, ov("fps_max 144\n// citadel_unit_status_dpi\nr_farz 5\nnew_var 1\n// ghost\n"))
        self.assertIn('fps_max "144"', r.text)
        self.assertIn('// citadel_unit_status_dpi "4"', r.text)
        self.assertIn('r_farz "5"', r.text)        # was commented, now active
        self.assertIn("999", r.text)               # sub-block untouched
        self.assertEqual(r.set[0], ("fps_max", '"0"', '"144"'))
        self.assertEqual(r.set[1][1], '//"1"')
        self.assertEqual(r.injected, [("new_var", '"1"')])
        self.assertEqual(r.not_found, ["ghost"])
        self.assertEqual(core.convars(r.text)["new_var"], ('"1"', False))
        core.check_braces(r.text)

    def test_trailing_comment_kept_and_idempotent(self):
        o = ov("r_size_cull_threshold 0.7\nnew_var 1\n")
        once = core.apply_overrides(UPSTREAM, o).text
        self.assertIn('r_size_cull_threshold "0.7" // keep an eye on this', once)
        self.assertEqual(core.apply_overrides(once, o).text, once)  # managed block is replaced, not duplicated
        self.assertEqual(once.count(core.MARK_OPEN), 1)

    def test_legacy_block_is_cleaned(self):
        legacy = UPSTREAM.replace("\t\tfps_max \"0\"", "        // ===== gameinfo-updater added convars -- x =====\n        a \"1\"\n"
                                  "        // ===== end gameinfo-updater added convars =====\n\t\tfps_max \"0\"", 1)
        out = core.apply_overrides(legacy, ov("fps_max 1\n")).text
        self.assertNotIn("gameinfo-updater", out)
        self.assertNotIn('a "1"', out)

    def test_crlf_preserved(self):
        out = core.apply_overrides(UPSTREAM.replace("\n", "\r\n"), ov("fps_max 1\nnew_var 2\n")).text
        self.assertNotIn("\n", out.replace("\r\n", ""))

    def test_no_block(self):
        with self.assertRaises(OptiError) as cm:
            core.apply_overrides('"GameInfo" { }', ov("a 1"))
        self.assertEqual(cm.exception.kind, "no_convars")

    def test_brace_check(self):
        with self.assertRaises(OptiError) as cm:
            core.check_braces("{ {")
        self.assertEqual(cm.exception.kind, "braces")
        core.check_braces("{ // }\n}")


class Compare(unittest.TestCase):
    def test_diff(self):
        old = {"a": ('"1"', False), "b": ('"1"', False), "c": ('"1"', False), "gone": ('"1"', True), "mine": ('"1"', False)}
        new = {"a": ('"2"', False), "b": ('"1"', True), "c": ('"1"', False), "fresh": ('"9"', False), "mine": ('"5"', False)}
        d = core.diff_convars(old, new, {"mine"})
        self.assertEqual(d["changed"], [("a", '"1"', '"2"')])
        self.assertEqual(d["toggled"], [("b", '"1"', False, True)])
        self.assertEqual(d["added"], [("fresh", '"9"', False)])
        self.assertEqual(d["removed"], [("gone", '"1"', True)])


class Network(unittest.TestCase):
    def test_urls(self):
        self.assertEqual(core.to_raw_url("https://github.com/Sqooky/OptimizationLock/blob/main/test_cfg/gameinfo.gi"),
                         "https://raw.githubusercontent.com/Sqooky/OptimizationLock/main/test_cfg/gameinfo.gi")
        self.assertTrue(core.to_raw_url("https://raw.githubusercontent.com/a/b/main/x.gi").startswith("https://raw."))
        for bad in ("http://github.com/a/b/blob/main/x", "https://evil.example/a/b/blob/main/x", "file:///etc/passwd",
                    "https://github.com/a/b"):
            with self.assertRaises(OptiError, msg=bad):
                core.to_raw_url(bad)

    def test_config_urls_encoded(self):
        self.assertIn("Sqooky%27s%20.gi/gameinfo.gi", core.config_url("sqooky"))
        with self.assertRaises(OptiError):
            core.config_url("nope")

    def fetch(self, data=None, exc=None):
        with mock.patch("urllib.request.urlopen", side_effect=exc) if exc else \
                mock.patch("urllib.request.urlopen", return_value=io.BytesIO(data)):
            return core.fetch_text("https://raw.githubusercontent.com/a/b/main/x")

    def test_fetch(self):
        self.assertIn("ConVars", self.fetch(UPSTREAM.encode()))
        for data, exc, kind in ((b"<html>404</html>", None, "not_gameinfo"),
                                (None, urllib.error.HTTPError("u", 404, "x", {}, None), "http"),
                                (None, urllib.error.URLError("dns"), "network"), (None, TimeoutError("t"), "network")):
            with self.assertRaises(OptiError) as cm:
                self.fetch(data, exc)
            self.assertEqual(cm.exception.kind, kind)


class Files(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.gi = Path(self.tmp.name) / "gameinfo.gi"
        self.gi.write_text('"GameInfo" { ConVars { fps_max "60" } }\n')

    def tearDown(self):
        self.tmp.cleanup()

    def test_update_writes_and_backs_up_old_content(self):
        rep = core.run_update(self.gi, UPSTREAM, ov("fps_max 144\n"), source="x")
        self.assertTrue(rep.written)
        self.assertIn('fps_max "144"', self.gi.read_text())
        self.assertIn('fps_max "60"', rep.backup.read_text())  # backup holds the file as it was

    def test_dry_run_and_diff(self):
        rep = core.run_update(self.gi, UPSTREAM, ov("fps_max 144\n"), dry_run=True, want_diff=True)
        self.assertFalse(rep.written)
        self.assertIn('fps_max "60"', self.gi.read_text())
        self.assertIn('+\t\tfps_max "144"', rep.diff)
        self.assertEqual(core.list_backups(self.gi), [])
        self.assertIn("DRY RUN", core.render_report(rep, "en"))

    def test_bad_result_is_not_written(self):
        with self.assertRaises(OptiError):
            core.run_update(self.gi, UPSTREAM + "{", ov(""))
        self.assertIn('"60"', self.gi.read_text())

    def test_new_file_has_no_backup(self):
        new = Path(self.tmp.name) / "sub" / "gameinfo.gi"
        rep = core.run_update(new, UPSTREAM, ov(""))
        self.assertTrue(new.is_file())
        self.assertIsNone(rep.backup)
        self.assertIn("No backup", core.render_report(rep, "en"))

    def test_restore_latest_and_specific(self):
        a = core.make_backup(self.gi)
        self.gi.write_text("changed")
        b = core.make_backup(self.gi)
        self.assertNotEqual(a, b)  # same second, different names
        os.utime(a, (1, 1))
        self.assertEqual(core.restore(self.gi), b)
        self.assertEqual(self.gi.read_text(), "changed")
        core.restore(self.gi, a)
        self.assertIn("fps_max", self.gi.read_text())

    def test_restore_without_backups(self):
        with self.assertRaises(OptiError) as cm:
            core.restore(self.gi)
        self.assertEqual(cm.exception.kind, "no_backup")

    def test_permission_error_is_friendly(self):
        with mock.patch("os.replace", side_effect=PermissionError), self.assertRaises(OptiError) as cm:
            core.write_atomic(self.gi, "x")
        self.assertEqual(cm.exception.kind, "locked")
        self.assertFalse(Path(str(self.gi) + ".tmp").exists())

    def test_detect_in_other_library(self):
        steam, lib = Path(self.tmp.name) / "Steam", Path(self.tmp.name) / "Games"
        (steam / "steamapps").mkdir(parents=True)
        (steam / "steamapps" / "libraryfolders.vdf").write_text(f'"libraryfolders" {{ "1" {{ "path" "{lib}" }} }}')
        target = lib / "steamapps/common/Deadlock/game/citadel/gameinfo.gi"
        target.parent.mkdir(parents=True)
        target.write_text("x")
        self.assertEqual(core.detect_gameinfo([steam]), target)
        self.assertIsNone(core.detect_gameinfo([Path(self.tmp.name) / "none"]))


MODS = '''"GameInfo"
{
\tConVars
\t{
\t\tfps_max "0"
\t}
\tFileSystem
\t{
\t\tSearchPaths
\t\t{
\t\t\tGame  "citadel/addons"
\t\t\tGame  "citadel"
\t\t\tGame  "core"
\t\t}
\t}
}
'''


class ModPaths(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.gi = Path(self.tmp.name) / "gameinfo.gi"
        self.modded = MODS.replace('Game  "citadel/addons"', 'Game  "citadel/grimoire"\n\t\t\tGame  "citadel/addons"')

    def test_keeps_mod_path_in_order(self):
        self.gi.write_text(self.modded)
        rep = core.run_update(self.gi, MODS, ov(""))
        self.assertEqual(rep.kept_paths, ["citadel/grimoire"])
        self.assertEqual(core.game_paths(self.gi.read_text()), ["citadel/grimoire", "citadel/addons", "citadel", "core"])
        self.assertTrue(core.is_applied(self.gi))

    def test_brings_back_after_reset_only(self):
        self.gi.write_text(MODS)  # reset by the game: no mark, mod line gone
        rep = core.run_update(self.gi, MODS, ov(""), remembered_paths=["citadel/grimoire"])
        self.assertIn("citadel/grimoire", core.game_paths(self.gi.read_text()))
        self.assertEqual(rep.extra_paths, ["citadel/grimoire"])
        self.gi.write_text(self.gi.read_text().replace('\t\t\tGame  "citadel/grimoire"\n', ""))  # user removed it
        rep = core.run_update(self.gi, MODS, ov(""), remembered_paths=["citadel/grimoire"])
        self.assertNotIn("citadel/grimoire", self.gi.read_text())
        self.assertEqual(rep.extra_paths, [])

    def test_mark_is_not_duplicated(self):
        self.gi.write_text(MODS)
        core.run_update(self.gi, MODS, ov(""))
        core.run_update(self.gi, self.gi.read_text().replace(core.APPLIED_MARK, ""), ov(""))
        self.assertEqual(self.gi.read_text().count(core.APPLIED_MARK), 1)


class Presets(unittest.TestCase):
    def test_set_and_read(self):
        text = core.set_preset("# mine\nfps_max 90\n// r_farz\n", "fov", "100")
        self.assertEqual(core.read_preset(text, "fov"), "100")
        self.assertEqual(core.read_preset(text, "fps"), "custom")
        text = core.set_preset(text, "fps", "144")
        self.assertEqual(core.read_preset(text, "fps"), "144")
        self.assertIn("# mine", text)
        self.assertIn("// r_farz", text)
        self.assertNotIn("fps_max 90", text)

    def test_fov_scale(self):
        for fov, aspect in ((80, "1.75"), (90, "2.15"), (100, "2.49"), (120, "3.09"), (500, "3.09")):
            self.assertEqual(core.fov_to_aspect(fov), aspect)
        self.assertEqual(core.read_preset(core.set_preset("", "fov", "120"), "fov"), "120")

    def test_empty_option_removes(self):
        text = core.set_preset("", "bloom", "off")
        self.assertEqual(core.set_preset(text, "bloom", ""), "")
        self.assertEqual(core.read_preset("", "bloom"), "")


class Texts(unittest.TestCase):
    def test_same_keys(self):
        self.assertEqual(set(i18n.STR["pt"]) ^ set(i18n.STR["en"]), set())

    def test_configs_have_labels_and_errors_format(self):
        for k in core.CONFIGS:
            self.assertIn(f"cfg.{k}", i18n.STR["en"])
        for lang in ("pt", "en"):
            for kind in ("network", "http", "bad_url", "not_gameinfo", "braces", "no_convars", "locked", "no_backup",
                         "unknown_config", "gameinfo_missing",
                         "game_running"):
                self.assertNotIn("err.", OptiError(kind, "d").text(lang), kind)  # key exists and formats


if __name__ == "__main__":
    unittest.main()
