"""Read-only 8 GiB recovery planner and live-ISO installer support."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess

GIB = 1024**3
SIZE = 8 * GIB
LABEL = "ArchRecovery"
PACKAGES = ("base", "linux", "linux-firmware", "e2fsprogs", "btrfs-progs", "timeshift",
            "arch-install-scripts", "grub", "efibootmgr", "dosfstools", "networkmanager",
            "vim", "less", "nano")


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def plan(devices, source, free):
    """Report estimates only. Deliberately no partition editor or apply mode."""
    path = source.split("[", 1)[0]
    matches = [(d, p) for d in devices for p in d.get("children", []) if p["path"] == path]
    require(len(matches) == 1, "Cannot identify a simple root partition. Inspect lsblk manually.")
    disk, root = matches[0]
    print("Read-only recovery plan for", disk["path"], disk.get("model") or "")
    print(f"Root {path}  {root['size']/GIB:.2f} GiB   filesystem available {free/GIB:.2f} GiB")
    print(f"Target {SIZE/GIB:.0f} GiB ext4, independent ArchRecovery UEFI entry, console and Timeshift CLI")
    existing = [p for p in disk["children"] if p.get("label") == LABEL]
    if existing:
        print("Recovery label found on", *(p["path"] for p in existing),
              "— verify by booting it. No additional space planned.")
        return
    require(root["fstype"] == "btrfs" and disk["pttype"] == "gpt", "Expected GPT and Btrfs.")
    print(f"If carved out of root, estimated remaining partition size {(root['size']-SIZE)/GIB:.2f} GiB.")
    if free <= SIZE or root["size"] < SIZE + 50 * GIB:
        print("Warning: insufficient headroom for this estimate.")
    print("Free bytes do not prove Btrfs can shrink. No resize or partition creation is performed.")
    print("For an existing system, prepare a backup and live USB first. See the installer guide.")


def boot_order(text):
    require(not re.search(r"^Boot[0-9a-fA-F]{4}\*?\s+ArchRecovery\b", text, re.M),
            "ArchRecovery already registered. Inspect firmware first.")
    match = re.search(r"^BootOrder:\s*([0-9a-fA-F,]+)$", text, re.M)
    require(match, "Cannot determine UEFI boot order")
    return match[1].upper().split(",")


def install(mnt, device, esp, microcode, run, output):
    """Called only after arch.py's live environment, signature and confirmation checks."""
    efi = esp["path"]
    run("mkfs.ext4", "-L", LABEL, device)
    run("mount", device, mnt)
    try:
        run("pacstrap", "-K", mnt, *PACKAGES, *microcode)
        root_uuid = output("blkid", "-s", "UUID", "-o", "value", device)
        require(re.fullmatch(r"[0-9a-fA-F-]{36}", root_uuid), "Invalid recovery UUID")
        etc = mnt / "etc"
        (etc / "fstab").write_text(f"UUID={root_uuid} / ext4 defaults 0 1\n")
        (etc / "hostname").write_text("arch-recovery\n")
        (etc / "motd").write_text(
            "Arch recovery console. No automatic restore.\n"
            "Inspect lsblk -f and findmnt / before mounting anything.\n"
            "Read /root/Recovery.md before using timeshift or arch-chroot.\n")
        guide = Path(__file__).with_name("Recovery.md")
        (mnt / "root/Recovery.md").write_text(guide.read_text())
        def chroot(*cmd):
            run("arch-chroot", mnt, *cmd)

        print("Set the separate recovery root password. Keep it somewhere accessible offline.")
        chroot("passwd", "root")
        chroot("mkinitcpio", "-P")
        for name in ("vmlinuz-linux", "initramfs-linux.img"):
            require((mnt / "boot" / name).stat().st_size > 0, f"Missing {name}")
        boot = mnt / "boot/efi"
        boot.mkdir(exist_ok=True)
        run("mount", "-o", "umask=0077", efi, boot)
        try:
            require(not (boot / "EFI" / LABEL).exists(), "Recovery EFI directory already exists")
            chroot("grub-install", "--target=x86_64-efi", "--efi-directory=/boot/efi",
                   "--bootloader-id=" + LABEL, "--no-nvram")
            chroot("grub-mkconfig", "-o", "/boot/grub/grub.cfg")
            chroot("grub-script-check", "/boot/grub/grub.cfg")
            config = (mnt / "boot/grub/grub.cfg").read_text()
            require(re.search(r"^\s*linux\s+/boot/vmlinuz-linux\s+.*root=UUID=" +
                              re.escape(root_uuid) + r"(?:\s|$)", config, re.M)
                    and "/boot/initramfs-linux.img" in config, "Review recovery GRUB root and initramfs")
            require((boot / "EFI" / LABEL / "grubx64.efi").stat().st_size > 0, "Missing recovery EFI loader")
        finally:
            run("umount", boot)
    finally:
        run("umount", mnt)
    # Append the rescue entry. Keep the existing firmware choices in their original order.
    order = boot_order(output("efibootmgr"))
    run("efibootmgr", "--create", "--index", str(len(order)), "--disk", esp["pkname"],
        "--part", str(esp["partn"]), "--label", LABEL, "--loader", r"\EFI\ArchRecovery\grubx64.efi")
    actual = output("efibootmgr")
    entry = re.search(r"^Boot([0-9A-Fa-f]{4})\*?\s+ArchRecovery\b", actual, re.M)
    require(entry and ("BootOrder: " + ",".join(order + [entry[1].upper()])) in actual.splitlines(),
            "Check firmware boot order manually before rebooting")
    print("Recovery installed. Test the ArchRecovery firmware entry and root login.")


if __name__ == "__main__":
    from arch import inventory, output
    argparse.ArgumentParser(description="Inspect current root and estimate 8 GiB recovery space.").parse_args()
    try:
        plan(inventory(), output("findmnt", "-nr", "-o", "SOURCE", "-M", "/"), shutil.disk_usage("/").free)
    except (OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error))
