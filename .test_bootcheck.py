"""Offline regression tests. No sudo, mounts or edits to GRUB."""
from pathlib import Path
from types import ModuleType
from unittest import TestCase, main, mock

tool = ModuleType("bootcheck")
source = Path(__file__).parent / "dot_local/bin/executable_bootcheck"
exec(compile(source.read_text(), str(source), "exec"), tool.__dict__)

SNAP = "/timeshift-btrfs/snapshots/2026-12-20_08-00-59/@"
ENTRY = """menuentry 'Arch' {
 linux /@/boot/vmlinuz-linux-surface root=UUID=test rw rootflags=subvol=@
 initrd /@/boot/intel-ucode.img /@/boot/initramfs-linux-surface.img
}
"""
MENU = f'linux "{SNAP}/boot/vmlinuz-linux" root=UUID=test rootflags=rw,subvol="{SNAP[1:]}"'


class BootTests(TestCase):
    def test_snapshot_stops_before_sudo(self):
        with mock.patch.object(tool, "run", return_value=f"btrfs {SNAP} test") as run:
            with self.assertRaisesRegex(ValueError, "Outside"):
                tool.audit(True, False)
            run.assert_called_once()

    def test_normal(self):
        kernel, _ = tool.check_normal(ENTRY, "test")
        self.assertEqual(kernel, "/@/boot/vmlinuz-linux-surface")

    def test_reject_mixed_boot(self):
        for data in (ENTRY.replace("/@/boot", SNAP + "/boot"),
                     ENTRY.replace("subvol=@", "subvolid=1729"),
                     ENTRY.replace("initramfs-linux-surface", "initramfs-linux"),
                     ENTRY.replace("UUID=test", "UUID=wrong")):
            with self.assertRaises(ValueError):
                tool.check_normal(data, "test")

    def test_snapshots(self):
        self.assertEqual(tool.check_menu(MENU, "test"), (["2026-12-20_08-00-59"], 0))
        bad = MENU.replace("rootflags=rw", "rootflags=subvol=/@ rootflags=rw")
        self.assertEqual(tool.check_menu(bad, "test")[1], 1)

    def test_fstab(self):
        data = "UUID=test / btrfs rw,subvol=/@\nUUID=test /home btrfs subvol=@home"
        tool.check_fstab(data, "test")
        with self.assertRaises(ValueError):
            tool.check_fstab(data.replace("rw", "rw,subvolid=1729"), "test")


if __name__ == "__main__":
    main()
