import os,sys

PACKAGES_FILE = "/home/aditya/.packages"

#command line options to specify which desktop enrivonment and compositor: 
#use the argparse library
import argparse
parser = argparse.ArgumentParser(description="Generate a list of installed packages based on desktop environment and compositor.")
parser.add_argument("--device", choices=["surface", "desktop"], required=True, help="Specify the desktop environment.")
parser.add_argument("--environment", choices=["gnome", "hyprland"], required=False, help="Specify the compositor.")

args = parser.parse_args()

device = args.device
environment = args.environment

# packages not allowed for desktop
surface_packages = set([
    "linux-surface", 
    "linux-surface-headers", 
    "linux-surface-firmware", 
    "surface-ipts-firmware"
])

# packages not allowed for surface
desktop_packages = set([
    "linux", 
    "linux-headers", 
    "linux-firmware"
])

# packages gnome desktop requires

gnome_packages = set([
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
    "xdg-desktop-portal-gnome"
])

wayland_packages = set([
    "wlr-randr",
    "rofi-wayland"
])

xorg_packages = set([
    "xorg",
    "xorg-server",
])

# packages for hyprland 
hyprland_packages = set([
    "hyprland",
    "wofi",
    "hyprpicker",
    "hyprpanel",
    "hyprshot",
    "hyprpaper",
])

cpu = set([
    "intel-ucode",
    "amd-ucode",
    "xf86-video-intel",
    "vulkan-intel"
])

# List all arch linux packages installed on the system
def list_installed_packages():
    try:
        # Use pacman to get the list of installed packages
        result = os.popen('pacman -Qqe').read()
        packages = result.strip().split('\n')
        package_list = [pkg.split(' ')[0] for pkg in packages]
        return package_list
    except Exception as e:
        print(f"Error retrieving package list: {e}")
        return []
    
packages = set(list_installed_packages())
packages = set([pkg for pkg in packages if pkg not in 
                surface_packages | 
                desktop_packages |
                hyprland_packages |
                wayland_packages | 
                xorg_packages |
                gnome_packages | 
                cpu])

packages_sorted = list(packages)
packages_sorted.sort()

packages_string = " ".join(packages_sorted)

#open output file and overwrite it with string
with open(PACKAGES_FILE, "w") as output: 
    output.write(packages_string)

print("done")