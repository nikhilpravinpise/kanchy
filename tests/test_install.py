import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import install  # noqa: E402


class Install(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name

    def path(self, name):
        return os.path.join(self.home, *name.split("/"))

    def write(self, name, text):
        os.makedirs(os.path.dirname(self.path(name)), exist_ok=True)
        with open(self.path(name), "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, name):
        with open(self.path(name), encoding="utf-8") as f:
            return f.read()

    def run_install(self, **options):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = install.install(self.home, **options)
        return code, out.getvalue()

    def test_every_mod_the_layout_names_is_installed_or_ships_with_herdr(self):
        self.run_install()
        names = set()

        def walk(node):
            if isinstance(node, dict):
                if isinstance(node.get("mod"), str):
                    names.add(node["mod"])
                node = list(node.values())
            if isinstance(node, list):
                for child in node:
                    walk(child)

        walk(json.loads(self.read("layouts/aura.json")))
        self.assertEqual({n for n in names if not os.path.isdir(self.path(f"mods/{n}"))}, {"pane"})

    def test_a_new_home_gets_the_files_but_no_partial_keys(self):
        code, out = self.run_install()
        self.assertEqual(code, 0)
        self.assertIn("open Herdr once", out)
        self.assertFalse(os.path.exists(self.path("keys.json")))
        self.assertTrue(os.path.exists(self.path("themes/factory.json")))

    def test_keys_are_added_and_yours_are_kept(self):
        self.write("keys.json", json.dumps({"global": {"alt-q": "app.palette", "f9": "app.help"}}))
        _, out = self.run_install()
        keys = json.loads(self.read("keys.json"))
        self.assertEqual(keys["global"]["alt-q"], "app.palette")
        self.assertEqual(keys["global"]["f9"], "app.help")
        self.assertEqual(keys["global"]["ctrl-shift-a"], "aura-dock.agents")
        self.assertIn("kept your binding for alt-q", out)

    def test_running_it_twice_changes_nothing(self):
        self.write("keys.json", "{}")
        self.run_install()
        before = self.read("keys.json")
        self.assertEqual(self.run_install()[0], 0)
        self.assertEqual(self.read("keys.json"), before)
        self.assertFalse([n for n in os.listdir(self.home) if n.startswith("replaced-")])

    def test_your_own_version_stops_it_before_anything_is_copied(self):
        self.write("mods/preview/main.js", "mine")
        code, out = self.run_install()
        self.assertEqual(code, 1)
        self.assertIn("mods/preview", out)
        self.assertEqual(os.listdir(self.path("mods")), ["preview"])

    def test_replace_moves_your_version_aside(self):
        self.write("mods/preview/main.js", "mine")
        self.assertEqual(self.run_install(replace=True)[0], 0)
        aside, = [n for n in os.listdir(self.home) if n.startswith("replaced-")]
        self.assertEqual(self.read(f"{aside}/mods/preview/main.js"), "mine")
        self.assertNotEqual(self.read("mods/preview/main.js"), "mine")


if __name__ == "__main__":
    unittest.main()
