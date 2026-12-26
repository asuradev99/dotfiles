"""Run from the checkout with python3 -B .test_setup.py."""
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

setup = runpy.run_path(str(Path(__file__).with_name(".setup.py")))
plan = setup["package_plan"]


class SetupTests(unittest.TestCase):
    def test_surface(self):
        base = plan("surface-dualboot", "gnome", [], "GenuineIntel")
        self.assertEqual(base, plan("surface-linux", "gnome", [], "GenuineIntel"))
        self.assertTrue({"linux-surface", "iptsd", "intel-ucode", "gnome-shell"} <= base)
        self.assertFalse({"hyprland", "amd-ucode", "rnote", "typst", "yay-debug"} & base)
        full = plan("surface-linux", "gnome", ["drawing", "presentations"], "GenuineIntel")
        self.assertEqual(full - base, setup["OPTIONAL_GROUPS"]["drawing"] |
                         setup["OPTIONAL_GROUPS"]["presentations"])

    def test_desktop(self):
        base = plan("desktop", "hyprland", [], "AuthenticAMD")
        self.assertTrue({"hyprland", "amd-ucode", "linux"} <= base)
        self.assertFalse({"iptsd", "linux-surface", "intel-ucode", "gdm"} & base)

    def simulate(self, installed, *args):
        with patch("sys.argv", ["dotsetup", *args]), patch("builtins.print"), \
             patch("os.geteuid", return_value=1000), patch("platform.machine", return_value="x86_64"), \
             patch("pathlib.Path.is_file", return_value=False), \
             patch("pathlib.Path.read_text", side_effect=["vendor_id: GenuineIntel", "base"]), \
             patch("subprocess.check_output", return_value=" ".join(installed)), \
             patch("subprocess.run") as run:
            setup["main"]()
            return [call.args[0] for call in run.call_args_list]

    def test_preview_and_install(self):
        installed = plan("desktop", "hyprland", [], "GenuineIntel") - {"hyprland"}
        self.assertEqual([cmd[0] for cmd in self.simulate(installed)], ["lsblk"])
        self.assertEqual(self.simulate(installed, "--install")[-1],
                         ["yay", "-S", "--needed", "--", "hyprland"])
        self.assertEqual([cmd[0] for cmd in self.simulate(installed | {"hyprland"}, "--install")],
                         ["lsblk"])


if __name__ == "__main__":
    unittest.main()
