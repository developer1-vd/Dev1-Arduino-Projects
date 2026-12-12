"""Scanner tests with fake game folders. Run:  python3 -m unittest discover tests"""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import scanner  # noqa: E402


class ScannerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text=""):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def test_desktop_games_only(self):
        self.write("apps/tux.desktop", "[Desktop Entry]\nType=Application\nName=SuperTux\n"
                   "Exec=supertux2 %U\nIcon=supertux\nCategories=Game;ArcadeGame;\n")
        self.write("apps/editor.desktop", "[Desktop Entry]\nType=Application\nName=Editor\n"
                   "Exec=gedit %F\nCategories=Utility;\n")
        self.write("apps/hidden.desktop", "[Desktop Entry]\nType=Application\nName=Hidden\n"
                   "Exec=hidden\nCategories=Game;\nNoDisplay=true\n")
        self.write("apps/flatpak.desktop", "[Desktop Entry]\nType=Application\nName=Prism Launcher\n"
                   "Exec=/usr/bin/flatpak run --branch=stable org.prismlauncher.PrismLauncher %U\n"
                   "Categories=Game;\n")
        games = scanner.scan_desktop([self.root / "apps"])
        names = {g["name"]: g for g in games}
        self.assertEqual(set(names), {"SuperTux", "Prism Launcher"})
        self.assertEqual(names["SuperTux"]["command"], ["supertux2"])  # %U removed
        self.assertEqual(names["Prism Launcher"]["command"][:2], ["/usr/bin/flatpak", "run"])

    def test_steam_library(self):
        steam = self.root / "Steam"
        self.write("Steam/steamapps/appmanifest_620.acf",
                   '"AppState"\n{\n\t"appid"\t\t"620"\n\t"name"\t\t"Portal 2"\n}\n')
        lib2 = self.root / "Games"
        self.write("Games/steamapps/appmanifest_70.acf", '"AppState"\n{\n"appid" "70"\n"name" "Half-Life"\n}\n')
        self.write("Steam/steamapps/libraryfolders.vdf",
                   f'"libraryfolders"\n{{\n"1"\n{{\n"path" "{lib2}"\n}}\n}}\n')
        games = scanner.scan_steam([steam])
        self.assertEqual(sorted(g["name"] for g in games), ["Half-Life", "Portal 2"])
        portal = next(g for g in games if g["name"] == "Portal 2")
        self.assertIn("steam://rungameid/620", portal["command"])

    def test_roms_with_retroarch_and_override(self):
        self.write("ROMs/nes/Super Game (USA) [!].nes")
        self.write("ROMs/snes/Other.sfc")
        self.write("ROMs/nes/readme.txt")
        self.write("ROMs/unknown/x.bin")
        cores = self.root / "cores"
        self.write("cores/fceumm_libretro.so")
        cfg = {"rom_dirs": [str(self.root / "ROMs")], "retroarch": "retroarch",
               "retroarch_cores_dir": str(cores), "emulators": {}}
        with mock.patch.object(scanner, "core_dirs", return_value=[cores]):
            games = {g["name"]: g for g in scanner.scan_roms(cfg)}
        self.assertEqual(set(games), {"Super Game", "Other"})
        self.assertEqual(games["Super Game"]["command"][:3],
                         ["retroarch", "-L", str(cores / "fceumm_libretro.so")])
        self.assertIsNone(games["Super Game"]["problem"])
        self.assertIn("snes9x", games["Other"]["problem"])  # core missing -> explained

        cfg["emulators"] = {"snes": ["snes9x-gtk", "{rom}"]}
        with mock.patch.object(scanner, "core_dirs", return_value=[cores]):
            other = next(g for g in scanner.scan_roms(cfg) if g["name"] == "Other")
        self.assertEqual(other["command"], ["snes9x-gtk", str(self.root / "ROMs/snes/Other.sfc")])

    def test_custom_and_hide(self):
        cfg = {"sources": {"desktop": False, "steam": False, "roms": False, "windows": False},
               "custom_games": [{"name": "My Game", "command": "~/games/mine --fullscreen"},
                                {"name": "Proton 9", "command": ["x"]}],
               "hide": ["proton"]}
        games = scanner.scan_all(cfg)
        self.assertEqual([g["name"] for g in games], ["My Game"])
        self.assertTrue(games[0]["command"][0].endswith("games/mine"))
        self.assertNotIn("~", games[0]["command"][0])

    def test_ids_are_stable(self):
        self.assertEqual(scanner.game_id("steam", "620"), scanner.game_id("steam", "620"))
        self.assertNotEqual(scanner.game_id("steam", "620"), scanner.game_id("roms", "620"))


if __name__ == "__main__":
    unittest.main()
