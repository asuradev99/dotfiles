"""Simulated installer, no block devices, firmware calls or external commands."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import arch
import recovery

disk = "/dev/nvme0n1"
root, efi, rescue = disk + "p3", disk + "p1", disk + "p2"
blank = dict(path=disk, type="disk", size=64 * arch.GIB, fstype=None,
             pttype=None, mountpoints=[], ro=False)
linux = dict(blank, path=root, type="part", pkname=disk, parttype=sorted(arch.LINUX)[0],
             partn=3, pttype="gpt", size=53 * arch.GIB)
esp = dict(linux, path=efi, partn=1, fstype="vfat", parttype=arch.ESP, size=2 * arch.GIB)
reserve = dict(linux, path=rescue, partn=2, size=8 * arch.GIB)
uuid = "01234567-0123-4567-89ab-123456789abc"
order = "BootOrder: 0020,0001\nBoot0020* USB\nBoot0001* Windows"


def existing(target=linux, boot=esp, recovery_part=reserve):
    return [dict(blank, pttype="gpt", children=[target, boot, recovery_part])]


class Installer(unittest.TestCase):
    def test_layout(self):
        self.assertEqual(arch.layout([blank], disk, None, None, None), (root, efi, rescue))
        self.assertEqual(arch.layout(existing(), None, root, efi, rescue), (root, efi, rescue))
        self.assertEqual(arch.layout(existing(), None, None, efi, rescue), (None, efi, rescue))
        self.assertEqual(arch.layout([dict(blank, path="/dev/sda")], "/dev/sda", None, None, None),
                         ("/dev/sda3", "/dev/sda1", "/dev/sda2"))
        self.assertIn("size=8GiB, type=L", arch.GPT)

    def test_refusals(self):
        for devices in (existing(), [dict(blank, size=60 * arch.GIB)]):
            with self.assertRaises(SystemExit):
                arch.layout(devices, disk, None, None, None)
        for change in (dict(fstype="ntfs"), dict(fstype="btrfs"), dict(ro=True),
                       dict(mountpoints=["/"]), dict(parttype=arch.ESP), dict(size=100),
                       dict(children=[{}]), dict(pkname="/dev/sdb")):
            for devices in (existing(dict(linux, **change)), existing(recovery_part=dict(reserve, **change))):
                with self.subTest(change=change), self.assertRaises(SystemExit):
                    arch.layout(devices, None, root, efi, rescue)
        for devices in (existing(boot=dict(esp, fstype="ntfs")),
                        existing(recovery_part=dict(reserve, size=9 * arch.GIB))):
            with self.assertRaises(SystemExit):
                arch.layout(devices, None, root, efi, rescue)
        with self.assertRaises(SystemExit):
            arch.layout(existing(), None, root, efi, root)

    def test_protect_efi(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "EFI/ArchLinux").mkdir(parents=True)
            with self.assertRaises(SystemExit):
                arch.check_boot(path)
            arch.check_boot(path, main=False)
            (path / "EFI/ArchRecovery").mkdir()
            with self.assertRaises(SystemExit):
                arch.check_boot(path, main=False)
        with self.assertRaises(SystemExit):
            recovery.boot_order(order + "\nBoot0003* ArchRecovery")

    def test_preview(self):
        for argv, devices in [(["--disk", disk, "--hostname", "test"], [blank]),
                              (["--root", root, "--efi", efi, "--recovery", rescue, "--hostname", "test"], existing()),
                              (["--recovery-only", "--efi", efi, "--recovery", rescue], existing())]:
            with patch.object(sys, "argv", ["arch.py", *argv]), patch.object(arch, "inventory", return_value=devices), \
                 patch.object(arch, "run") as run, patch.object(arch, "provision") as provision, patch("builtins.print"):
                arch.main()
                run.assert_not_called()
                provision.assert_not_called()

    def test_no_writes_on_cancellation_or_signature(self):
        args = ["arch.py", "--recovery-only", "--efi", efi, "--recovery", rescue, "--install"]
        for confirmation, expected in (("no", "Cancelled"), ("FORMAT " + rescue, "signatures")):
            with tempfile.TemporaryDirectory() as tmp, patch.object(sys, "argv", args), \
                 patch.object(arch, "MNT", Path(tmp)), patch.object(arch, "inventory", return_value=existing()), \
                 patch.object(arch, "output", side_effect=[order, "ext4"]), patch("builtins.print"), \
                 patch("builtins.input", return_value=confirmation), patch("os.geteuid", return_value=0), \
                 patch("platform.machine", return_value="x86_64"), patch("shutil.which", return_value=True), \
                 patch.object(Path, "is_dir", return_value=True), patch.object(Path, "is_mount", return_value=False), \
                 patch("subprocess.run", return_value=SimpleNamespace(stdout="--index", stderr="")) as runner, \
                 patch.object(arch, "provision") as provision, self.assertRaisesRegex(SystemExit, expected):
                arch.main()
            provision.assert_not_called()
            self.assertEqual([c.args[0][0] for c in runner.call_args_list], ["efibootmgr", "lsblk"])

    def simulate(self, fresh=False, only=False):
        args = SimpleNamespace(disk=disk if fresh else None, hostname="arch-test",
                               user="user", timezone="America/New_York")
        firmware = iter([order, order.replace("0020,0001", "0020,0001,0003") + "\nBoot0003* ArchRecovery"])
        def response(tool, *args):
            if tool == "efibootmgr":
                return next(firmware)
            if tool == "blkid":
                return uuid if args[-1] == rescue else "AAAA-BBBB"
            if tool == "genfstab":
                return ("UUID=test / btrfs rw,subvol=/@ 0 0\n"
                        "UUID=test /home btrfs rw,subvol=/@home 0 0\n"
                        "UUID=test /boot/efi vfat defaults 0 2")
            if tool == "wipefs":
                return ""
            raise AssertionError(tool)

        with tempfile.TemporaryDirectory() as tmp:
            mnt = Path(tmp)
            for directory in ("etc/systemd", "etc/sudoers.d", "etc/grub.d", "root", "boot/grub"):
                (mnt / directory).mkdir(parents=True)
            for name in ("vmlinuz-linux", "initramfs-linux.img"):
                (mnt / "boot" / name).write_text("simulated")
            (mnt / "boot/grub/grub.cfg").write_text(
                f"linux /boot/vmlinuz-linux root=UUID={uuid} rw\n initrd /boot/initramfs-linux.img")
            def simulate_call(*cmd, **kwargs):
                if "--bootloader-id=ArchRecovery" in cmd:
                    path = mnt / "boot/efi/EFI/ArchRecovery"
                    path.mkdir(parents=True)
                    (path / "grubx64.efi").write_text("simulated")
                if cmd == ("umount", mnt) and (mnt / "root/Recovery.md").exists():
                    self.assertEqual((mnt / "etc/fstab").read_text(), f"UUID={uuid} / ext4 defaults 0 1\n")
                    # Simulate the mount point disappearing before the main install.
                    (mnt / "boot/efi").rename(mnt / "old-esp")
                    (mnt / "root/Recovery.md").rename(mnt / "offline-guide")
            runner = Mock(side_effect=simulate_call)
            inventories = ([existing(boot=dict(esp, fstype=None))] if fresh else []) + [existing(), existing()]
            with patch.multiple(arch, MNT=mnt, run=runner, output=response, inventory=lambda: inventories.pop(0)), \
                 patch("builtins.print"):
                arch.provision(None if only else root, efi, rescue, args)
            calls = [call.args for call in runner.call_args_list]
            self.assertIn(("mkfs.ext4", "-L", "ArchRecovery", rescue), calls)
            self.assertTrue(any("timeshift" in c and "btrfs-progs" in c for c in calls))
            self.assertTrue(any("--no-nvram" in c and "--bootloader-id=ArchRecovery" in c for c in calls))
            self.assertTrue(any(c[:4] == ("efibootmgr", "--create", "--index", "2") for c in calls))
            if only:
                self.assertFalse(any(c[0] in {"sfdisk", "mkfs.fat", "mkfs.btrfs", "btrfs"} for c in calls))
                self.assertFalse((mnt / "etc/grub.d/40_custom").exists())
            else:
                self.assertEqual((mnt / "etc/hostname").read_text(), "arch-test\n")
                self.assertEqual(sum(c[0] == "btrfs" for c in calls), len(arch.VOLUMES))
                self.assertIn(("mkfs.btrfs", root), calls)
                self.assertIn("chainloader /EFI/ArchRecovery/grubx64.efi", (mnt / "etc/grub.d/40_custom").read_text())
            return calls

    def test_dualboot(self):
        calls = self.simulate()
        self.assertFalse(any(c[0] in {"sfdisk", "mkfs.fat"} for c in calls))

    def test_blank(self):
        calls = self.simulate(fresh=True)
        self.assertIn(("mkfs.fat", "-F", "32", efi), calls)
        self.assertEqual(calls[0][0], "sfdisk")

    def test_recovery_only(self):
        self.simulate(only=True)

    def test_planner(self):
        with patch("builtins.print") as printer:
            recovery.plan(existing(dict(linux, fstype="btrfs")), root + "[/@]", 15 * arch.GIB)
            self.assertIn("45.00 GiB", str(printer.call_args_list))
        with self.assertRaises(SystemExit):
            recovery.plan(existing(), "/dev/mapper/unknown", 100)


if __name__ == "__main__":
    unittest.main()
