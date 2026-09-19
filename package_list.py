#!/usr/bin/env python3
"""Write packages shared by every machine to dot_packages.

The lists below contain packages that belong to a particular machine class or
desktop environment.  Run this on a configured Arch machine after updating
those lists; the output intentionally excludes every non-shared package.
"""

import argparse
import subprocess
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parent
DEFAULT_OUTPUT = REPOSITORY_ROOT / "dot_packages"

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
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"output path (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args()

    shared_packages = sorted(
        installed_explicit_packages()
        - MACHINE_SPECIFIC_PACKAGES
        - ENVIRONMENT_SPECIFIC_PACKAGES
    )
    args.output.write_text(" ".join(shared_packages) + "\n")
    print(f"Wrote {len(shared_packages)} shared packages to {args.output}")


if __name__ == "__main__":
    main()
