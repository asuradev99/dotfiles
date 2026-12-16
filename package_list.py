#!/usr/bin/env python3
"""Write packages shared by every machine to dot_packages.

The lists below contain packages that belong to a particular machine class or
desktop environment.  Run this on a configured Arch machine after updating
those lists; the output intentionally excludes every non-shared package.
"""

import argparse
import shutil
import subprocess
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parent
DEFAULT_OUTPUT = REPOSITORY_ROOT / "dot_packages"

OPTIONAL_GROUPS = {
    "drawing": {"inkscape", "krita", "rnote", "xournalpp"},
    "presentations": {"libreoffice-fresh", "typst"},
}
OPTIONAL_PACKAGES = set().union(*OPTIONAL_GROUPS.values())

SURFACE_PACKAGES = {
    "linux-surface", 
    "linux-surface-headers", 
    "linux-surface-firmware", 
    "surface-ipts-firmware",
    "ipts-uapi-dkms-git",
    "iptsd",
    "linux-firmware-marvell",
}

DESKTOP_GRAPHICS_PACKAGES = {
    "linux", 
    "linux-headers", 
    "linux-firmware",
    "intel-ucode",
    "amd-ucode",
    "xf86-video-intel",
    "vulkan-intel",
}

LAPTOP_PACKAGES = {
    "acpi",
    "acpitool",
    "auto-cpufreq",
    "brightnessctl",
    "powertop",
    "tlp",
    "tlp-rdw",
    "tlpui",
}

PERIPHERAL_PACKAGES = {
    "brother-hll2340dw",
}

GNOME_PACKAGES = {
    "gnome-backgrounds",
    "gnome-browser-connector",
    "gnome-calculator",
    "gnome-calendar",
    "gnome-characters",
    "gnome-clocks",
    "gnome-color-manager",
    "gnome-connections",
    "gnome-console",
    "gnome-contacts",
    "gnome-control-center",
    "gnome-disk-utility",
    "gnome-font-viewer",
    "gnome-keyring",
    "gnome-logs",
    "gnome-maps",
    "gnome-menus",
    "gnome-music",
    "gnome-photos",
    "gnome-remote-desktop",
    "gnome-screenshot",
    "gnome-session",
    "gnome-settings-daemon",
    "gnome-shell",
    "gnome-shell-extensions",
    "gnome-software",
    "gnome-system-monitor",
    "gnome-text-editor",
    "gnome-themes-extra",
    "gnome-tour",
    "gnome-tweaks",
    "gnome-user-docs",
    "gnome-user-share",
    "gnome-weather",
    "xdg-desktop-portal-gnome",
    "gdm",
}

WAYLAND_PACKAGES = {
    "wlr-randr",
    "rofi-wayland",
}

XORG_PACKAGES = {
    "xorg",
    "xorg-server",
}

HYPRLAND_PACKAGES = {
    "dolphin",
    "xdg-desktop-portal-hyprland",
    "ags-hyprpanel-git",
    "awww",
    "dunst",
    "gtk-layer-shell",
    "hyprland",
    "wofi",
    "ly",
    "hyprpicker",
    "hyprpanel",
    "hyprshot",
    "hyprpaper",
    "nwg-look",
    "rofi",
    "swww",
}

MACHINE_SPECIFIC_PACKAGES = (
    SURFACE_PACKAGES
    | DESKTOP_GRAPHICS_PACKAGES
    | LAPTOP_PACKAGES
    | PERIPHERAL_PACKAGES
)
ENVIRONMENT_SPECIFIC_PACKAGES = (
    GNOME_PACKAGES | WAYLAND_PACKAGES | XORG_PACKAGES | HYPRLAND_PACKAGES
)


def installed_explicit_packages() -> set[str]:
    result = subprocess.run(
        ["pacman", "-Qqe"], check=True, text=True, capture_output=True
    )
    return set(result.stdout.split())


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the package list shared by all machines."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Compare the current machine without writing files")
    mode.add_argument("--list", choices=["shared", *OPTIONAL_GROUPS], help="Print a package group")
    mode.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"output path (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args()

    if args.list:
        packages = DEFAULT_OUTPUT.read_text().split() if args.list == "shared" else OPTIONAL_GROUPS[args.list]
        print(" ".join(sorted(packages)))
        return

    shared_packages = sorted(
        installed_explicit_packages()
        - MACHINE_SPECIFIC_PACKAGES
        - ENVIRONMENT_SPECIFIC_PACKAGES
        - OPTIONAL_PACKAGES
    )
    if args.check:
        installed = set(subprocess.check_output(["pacman", "-Qq"], text=True).split())
        shared = set(DEFAULT_OUTPUT.read_text().split())
        for name, packages in {"shared": shared, **OPTIONAL_GROUPS}.items():
            missing = sorted(packages - installed)
            print(f"{name}: {len(packages) - len(missing)}/{len(packages)} installed via pacman")
            for package in missing:
                executable = shutil.which(package)
                detail = f" (found {executable})" if executable else ""
                print(f"  Missing package: {package}{detail}")
        extras = sorted(set(shared_packages) - shared)
        if extras:
            print("Unclassified explicit packages:", " ".join(extras))
        return

    args.output.write_text(" ".join(shared_packages) + "\n")
    print(f"Wrote {len(shared_packages)} shared packages to {args.output}")


if __name__ == "__main__":
    main()
