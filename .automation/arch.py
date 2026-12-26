"""Install a minimal x86_64 UEFI Arch system from the live ISO. Preview by default."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess

import recovery
from recovery import GIB, require

ESP = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"
LINUX = {"0fc63daf-8483-4772-8e79-3d69d8477de4", "4f68bce3-e8cd-4db1-96e7-fbcaf984b709"}
GPT = "label: gpt\nsize=2GiB, type=U\nsize=8GiB, type=L, name=ArchRecovery\ntype=L\n"
VOLUMES = {"@": "/", "@home": "/home", "@root": "/root", "@srv": "/srv",
           "@log": "/var/log", "@cache": "/var/cache", "@tmp": "/tmp", "@swap": "/swap"}
MNT = Path("/mnt")


def run(*args, data=None):
    subprocess.run(args, input=data, text=True, check=True)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def inventory():
    fields = "PATH,TYPE,SIZE,FSTYPE,PTTYPE,PARTTYPE,PKNAME,RO,MOUNTPOINTS,MODEL,SERIAL,PARTN,LABEL,PARTUUID,UUID"
    return json.loads(output("lsblk", "--json", "--bytes", "--paths", "--tree", "-o", fields))["blockdevices"]


def layout(devices, disk, root, efi, rescue):
    def get(items, name):
        matches = [item for item in items if item["path"] == name]
        require(len(matches) == 1, f"Expected one device named {name}")
        dev = matches[0]
        require(not dev["ro"] and not any(dev["mountpoints"] or []) and not dev.get("children"),
                f"{name} is mounted, read-only, partitioned or in use")
        return dev

    if disk:
        dev = get(devices, disk)
        require(dev["type"] == "disk" and not dev["pttype"] and not dev["fstype"],
                "Whole-disk mode requires a blank disk with no partition table")
        require(dev["size"] >= 61 * GIB, "Need 61 GiB including 8 GiB recovery and GPT alignment")
        prefix = disk + ("p" if disk[-1].isdigit() else "")
        return prefix + "3", prefix + "1", prefix + "2"
    parts = [part for dev in devices for part in dev.get("children", []) if part["type"] == "part"]
    boot, reserve = get(parts, efi), get(parts, rescue)
    require(boot["parttype"] == ESP and boot["fstype"] == "vfat", "Expected an existing FAT EFI partition")
    require(boot["pttype"] == "gpt" and boot.get("partn"), "Expected a numbered GPT EFI partition")
    require(root != rescue, "Select different Linux and recovery partitions")
    targets = [reserve]
    if root:
        targets.append(get(parts, root))
    for part in targets:
        require(part["pkname"] == boot["pkname"] and part["pttype"] == "gpt" and
                part["parttype"] in LINUX and not part["fstype"], "Need empty Linux partitions on the EFI disk")
        if part is reserve:
            require(part["size"] == recovery.SIZE, "Select an empty 8 GiB recovery partition")
        else:
            require(part["size"] >= 50 * GIB, "Root needs at least 50 GiB")
    return root, efi, rescue


def check_boot(boot, main=True):
    if main:
        require(not (boot / "EFI/ArchLinux").exists(), "Existing ArchLinux EFI files. Inspect before continuing.")
    require(not (boot / "EFI/ArchRecovery").exists(), "Existing ArchRecovery EFI files. Inspect before continuing.")
    require(shutil.disk_usage(boot).free > 32 * 1024**2, "Insufficient EFI space")


def provision(root, efi, rescue, args):
    cpu = Path("/proc/cpuinfo").read_text()
    microcode = ["intel-ucode"] if "GenuineIntel" in cpu else ["amd-ucode"] if "AuthenticAMD" in cpu else []
    if args.disk:
        run("sfdisk", "--wipe", "never", "--wipe-partitions", "never", args.disk, data=GPT)
        run("udevadm", "settle")
        # Verify the actual partition paths and parent before formatting.
        devices = inventory()
        disk = next(d for d in devices if d["path"] == args.disk)
        parts = {p["path"]: p for p in disk["children"]}
        require(set(parts) == {root, efi, rescue} and parts[efi]["parttype"] == ESP
                and parts[root]["parttype"] in LINUX and parts[root]["size"] >= 50 * GIB
                and parts[rescue]["parttype"] in LINUX and parts[rescue]["size"] == recovery.SIZE
                and parts[efi]["partn"] == 1, "Unexpected new partitions")
        for part in parts.values():
            require(not part["ro"] and not part.get("children") and not any(part["mountpoints"] or []) and not part["fstype"]
                    and not output("wipefs", "--no-act", "--output", "TYPE", part["path"]),
                    "New partition contains data or is in use")
        run("mkfs.fat", "-F", "32", efi)
        run("udevadm", "settle")
    else:
        run("mount", "-o", "ro,umask=0077", efi, MNT)
        try:
            check_boot(MNT, main=bool(root))
        finally:
            run("umount", MNT)
    devices = inventory()
    layout(devices, None, root, efi, rescue)
    require(not output("wipefs", "--no-act", "--output", "TYPE", rescue),
            "Recovery target has a filesystem signature")
    esp = next(p for d in devices for p in d.get("children", []) if p["path"] == efi)
    require(esp.get("pkname") and esp.get("partn"), "Missing EFI parent or partition number")
    original_root = next((p for d in devices for p in d.get("children", []) if p["path"] == root), None)
    recovery.install(MNT, rescue, esp, microcode, run, output)
    if not root:
        return
    # The recovery install may have taken several minutes. Check again before formatting root.
    refreshed = [p for d in inventory() for p in d.get("children", [])]
    require(esp in refreshed, "EFI target changed during recovery installation")
    target = next((p for p in refreshed if p["path"] == root), None)
    require(target and target == original_root, "Root partition changed during recovery installation")
    require(target["pkname"] == esp["pkname"] and target["parttype"] in LINUX
            and not target["ro"] and not target["fstype"] and not any(target["mountpoints"] or [])
            and not target.get("children") and not output("wipefs", "--no-act", "--output", "TYPE", root),
            "Root target changed or is in use")
    run("mkfs.btrfs", root)
    run("mount", root, MNT)
    for name in VOLUMES:
        run("btrfs", "subvolume", "create", MNT / name)
    run("umount", MNT)
    for name, path in VOLUMES.items():
        target = MNT / path.lstrip("/")
        target.mkdir(parents=True, exist_ok=True)
        run("mount", "-o", f"noatime,compress=zstd:3,subvol={name}", root, target)
    (MNT / "tmp").chmod(0o1777)
    (MNT / "root").chmod(0o700)
    (MNT / "swap").chmod(0o700)
    boot = MNT / "boot/efi"
    boot.mkdir(parents=True)
    run("mount", "-o", "umask=0077", efi, boot)
    require(not (boot / "EFI/ArchLinux").exists(), "Existing ArchLinux EFI files")
    packages = ["base", "linux", "linux-firmware", "btrfs-progs", "networkmanager", "sudo",
                "grub", "efibootmgr", "git", "base-devel", "python", "chezmoi", "vim",
                "zram-generator", "os-prober"]
    run("pacstrap", "-K", MNT, *packages, *microcode)
    etc = MNT / "etc"
    fstab = output("genfstab", "-U", MNT)
    require("UUID=" in fstab and "/boot/efi" in fstab, "Incomplete fstab")
    for path, name in (("/", "@"), ("/home", "@home")):
        entries = [row.split() for row in fstab.splitlines() if row.startswith("UUID=")
                   and len(row.split()) >= 4 and row.split()[1] == path]
        require(len(entries) == 1 and entries[0][2] == "btrfs"
                and ("subvol=" + name in entries[0][3].split(",")
                     or "subvol=/" + name in entries[0][3].split(","))
                and "subvolid=" not in entries[0][3], f"Review generated Btrfs mount for {path}")
    (etc / "fstab").write_text(fstab + "\n")
    (etc / "hostname").write_text(args.hostname + "\n")
    (etc / "locale.gen").write_text("en_US.UTF-8 UTF-8\n")
    (etc / "locale.conf").write_text("LANG=en_US.UTF-8\n")
    (etc / "systemd/zram-generator.conf").write_text("[zram0]\nzram-size = min(ram / 2, 4096)\n")
    rule = etc / "sudoers.d/10-wheel"
    rule.write_text("%wheel ALL=(ALL:ALL) ALL\n")
    rule.chmod(0o440)

    def chroot(*cmd):
        run("arch-chroot", MNT, *cmd)

    chroot("visudo", "-c")
    chroot("ln", "-sf", "/usr/share/zoneinfo/" + args.timezone, "/etc/localtime")
    chroot("locale-gen")
    chroot("systemctl", "enable", "NetworkManager.service", "fstrim.timer")
    chroot("useradd", "-m", "-G", "wheel", args.user)
    chroot("passwd", args.user)
    chroot("mkinitcpio", "-P")
    chroot("grub-install", "--target=x86_64-efi", "--efi-directory=/boot/efi", "--bootloader-id=ArchLinux")
    esp_uuid = output("blkid", "-s", "UUID", "-o", "value", efi)
    require(re.fullmatch(r"[0-9a-fA-F]{4}-[0-9a-fA-F]{4}", esp_uuid), "Unexpected FAT UUID")
    with (etc / "grub.d/40_custom").open("a") as custom:
        custom.write("\nmenuentry 'ArchRecovery' {\n"
                     f"    search --no-floppy --fs-uuid --set=root {esp_uuid}\n"
                     "    chainloader /EFI/ArchRecovery/grubx64.efi\n}\n")
    chroot("grub-mkconfig", "-o", "/boot/grub/grub.cfg")
    chroot("grub-script-check", "/boot/grub/grub.cfg")
    print("Installed. Review /mnt/etc/fstab and /mnt/boot/grub/grub.cfg before unmounting.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--disk", help="blank disk for a new GPT")
    mode.add_argument("--root", help="unformatted Linux partition alongside Windows")
    mode.add_argument("--recovery-only", action="store_true", help="add recovery to a prepared empty partition")
    parser.add_argument("--efi", help="existing EFI partition when reusing GPT")
    parser.add_argument("--recovery", help="empty 8 GiB Linux partition on the same GPT disk")
    parser.add_argument("--user", default="aditya")
    parser.add_argument("--hostname")
    parser.add_argument("--timezone", default="America/New_York")
    parser.add_argument("--install", action="store_true")
    args = parser.parse_args()
    if args.disk:
        require(not args.efi and not args.recovery, "Blank disks create both EFI and recovery automatically")
    else:
        require(args.efi and args.recovery, "Supply both --efi and an empty 8 GiB --recovery partition")
    if args.recovery_only:
        args.hostname = "arch-recovery"
    require(args.hostname, "New systems require --hostname")
    require(re.fullmatch("[a-z_][a-z0-9_-]{0,30}", args.user) and args.user != "root", "Invalid username")
    require(re.fullmatch("[a-z0-9][a-z0-9-]{0,61}[a-z0-9]", args.hostname), "Invalid hostname")
    zone = Path("/usr/share/zoneinfo") / args.timezone
    require(zone.resolve().is_relative_to("/usr/share/zoneinfo") and zone.is_file()
            and not args.timezone.startswith("/"), "Invalid timezone")
    devices = inventory()
    root, efi, rescue = layout(devices, args.disk, args.root, args.efi, args.recovery)
    targets = [args.disk] if args.disk else [p for p in (root, rescue) if p]
    print("Create GPT and format 2 GiB ESP" if args.disk else "Reuse EFI without formatting", efi)
    print("Format 8 GiB ext4 recovery", rescue, "with stock Arch kernel, Timeshift CLI and Btrfs tools")
    print("Add ArchRecovery UEFI entry and set a separate recovery root password")
    if root:
        print("Format Btrfs", root, "with subvolumes", *VOLUMES)
        print("Arch Linux, GRUB, zram, NetworkManager", args.user, args.hostname, args.timezone)
    else:
        print("Keep the installed OS and its GRUB configuration unchanged.")
    if not args.install:
        print("Preview only. No writes.")
        return
    require(os.geteuid() == 0 and platform.machine() == "x86_64" and Path("/run/archiso").is_dir()
            and Path("/sys/firmware/efi/efivars").is_dir(), "Boot the x86_64 Arch ISO in UEFI mode")
    for tool in ("sfdisk", "wipefs", "mkfs.fat", "mkfs.btrfs", "pacstrap", "genfstab",
                 "arch-chroot", "btrfs", "udevadm", "mount", "umount", "mkfs.ext4", "efibootmgr", "blkid"):
        require(shutil.which(tool), f"Missing {tool}")
    require(not MNT.is_symlink() and not MNT.is_mount() and not any(MNT.iterdir()), "Need an empty /mnt")
    require(Path(__file__).with_name("Recovery.md").is_file(), "Missing offline recovery guide")
    recovery.boot_order(output("efibootmgr"))
    help_text = subprocess.run(["efibootmgr", "--help"], capture_output=True, text=True)
    require("--index" in help_text.stdout + help_text.stderr, "Need efibootmgr with --index support")
    run("lsblk", "-o", "NAME,SIZE,FSTYPE,MODEL,SERIAL,MOUNTPOINTS")
    confirmation = "FORMAT " + " ".join(targets)
    require(input(f"Type {confirmation} to continue: ") == confirmation, "Cancelled")
    require(inventory() == devices, "Device list changed. Review again.")
    for target in targets:
        require(not output("wipefs", "--no-act", "--output", "TYPE", target),
                f"Found existing data signatures on {target}")
    provision(root, efi, rescue, args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error))
