"""Preview or install missing packages after the base Arch install."""
import argparse
import os
from pathlib import Path
import platform
import subprocess

from package_list import DEFAULT_OUTPUT, OPTIONAL_GROUPS

PROFILES = {"desktop": "hyprland", "surface-dualboot": "gnome", "surface-linux": "gnome"}
# Only install the subset needed for the selected session. The exclusion
# lists in package_list.py include alternatives and legacy packages.
SESSIONS = {
    "gnome": {"gnome-shell", "gnome-session", "gnome-control-center",
              "gnome-keyring", "gdm", "xdg-desktop-portal-gnome"},
    "hyprland": {"hyprland", "hyprpaper", "hyprpicker", "hyprshot", "rofi",
                 "ags-hyprpanel-git", "ly", "xdg-desktop-portal-hyprland", "dolphin"},
}
SURFACE = {"linux-surface", "linux-surface-headers", "iptsd"}


def package_plan(profile, session, extras, vendor):
    shared = set(DEFAULT_OUTPUT.read_text().split())
    # yay-debug is a local build output, not an install target.
    packages = shared - {"yay-debug"}
    packages.update({"linux", "linux-firmware", "libnotify"}, SESSIONS[session])
    if profile.startswith("surface-"):
        packages.update(SURFACE)
    microcode = {"GenuineIntel": "intel-ucode", "AuthenticAMD": "amd-ucode"}
    if vendor in microcode:
        packages.add(microcode[vendor])
    for group in extras:
        packages.update(OPTIONAL_GROUPS[group])
    return packages


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Other commands: dotsetup recovery (read only), dotsetup clean [--apply], dotsetup gnome [--apply], dotsetup stylus [--apply]. "
        "All preview first by default."))
    parser.add_argument("--profile", choices=PROFILES, help="default: Surface dual boot or desktop")
    parser.add_argument("--session", choices=SESSIONS, help="override the profile's session")
    parser.add_argument("--with", dest="extras", action="append", default=[],
                        choices=OPTIONAL_GROUPS, help="include an optional group (repeatable)")
    parser.add_argument("--install", action="store_true", help="install missing packages via yay")
    parser.add_argument("--enable-alerts", action="store_true", help="enable the installed dotcheck timer")
    args = parser.parse_args()

    product = Path("/sys/class/dmi/id/product_name")
    model = product.read_text().strip() if product.is_file() else "Unknown"
    surface = model.startswith("Surface Pro")
    profile = args.profile or ("surface-dualboot" if surface else "desktop")
    session = args.session or PROFILES[profile]
    if args.install:
        if os.geteuid() == 0:
            parser.error("Run as your normal user so yay can build AUR packages.")
        if surface != profile.startswith("surface-"):
            parser.error("Hardware and profile differ. Preview only.")
        if platform.machine() != "x86_64":
            parser.error("Installation is only configured for x86_64 Arch.")
    vendor = next((line.split(":")[-1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                   if line.startswith("vendor_id")), "")
    packages = package_plan(profile, session, args.extras, vendor)
    installed = set(subprocess.check_output(["pacman", "-Qq"], text=True).split())
    missing = sorted(packages - installed)
    print(f"{model} | {profile} | {session} | optional groups: {', '.join(args.extras) or 'none'}")
    print("Current disks (read only). No partition or boot changes.", flush=True)
    subprocess.run(["lsblk", "-e7", "-o", "NAME,TYPE,FSTYPE,SIZE"], check=True)
    print(f"{len(packages) - len(missing)}/{len(packages)} planned packages installed")
    if missing:
        print("Missing:", " ".join(missing))
    if "rnote" in missing and (Path.home() / ".local/bin/rnote").exists():
        print("Local ~/.local/bin/rnote may take precedence over the packaged version.")
    if not args.install and not args.enable_alerts:
        print("Preview only. Use --install for packages or --enable-alerts for disk warnings.")
    if args.install and missing:
        if SURFACE.intersection(missing):
            subprocess.run(["pacman", "-Si", *sorted(SURFACE.intersection(missing))],
                           check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["yay", "-S", "--needed", "--", *missing], check=True)
    if args.enable_alerts:
        subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
        subprocess.run(["systemctl", "--user", "enable", "--now", "dotcheck.timer"], check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error))
