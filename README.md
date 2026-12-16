# Arch desktop and Surface Pro dotfiles

On a working machine, start with `dotsetup` and `dotcheck`. Both are read-only
without flags. For a new computer with no Linux installation, start with
[Installing Arch from USB](#installing-arch-from-usb).

| Command | What it does |
| --- | --- |
| `dotcheck` | Shows free space, cache sizes, package differences and Surface touch service status |
| `dotsetup` | Detects this machine and previews missing packages |
| `dotsetup --with drawing --with presentations` | Includes both optional app groups in the preview |
| `dotsetup --profile desktop` | Compares the desktop plan against this machine |
| `dotsetup gnome` | Previews selected GNOME preferences |
| `dotsetup stylus` | Checks the Surface Pro 8 controller, driver and calibration |
| `dotsetup clean` | Preview regenerable VS Code, Slack and Discord caches |
| `dotsetup --enable-alerts` | Enables a user timer for low disk space |

## Set up an existing Arch system

Use a regular user account. Install the prerequisites and initialize the
checkout once. Skip initialization if this repository is already your
chezmoi source. The checkout must contain the automation scripts.

```bash
sudo pacman -Syu --needed git base-devel chezmoi python libnotify
chezmoi init https://github.com/asuradev99/dotfiles.git
cd "$(chezmoi source-path)"
python3 -B .setup.py
chezmoi diff
```

Review local changes first. To start with only the setup tools and timer,
run these commands in Bash. Use `~/.local/bin/dotsetup` if the directory
is not yet on your PATH.

```bash
mkdir -p ~/.local/bin ~/.config/systemd/user
chezmoi apply ~/.local/bin/dotsetup ~/.local/bin/dotcheck \
  ~/.config/systemd/user/dotcheck.service ~/.config/systemd/user/dotcheck.timer
dotsetup
dotsetup --enable-alerts
```

After reviewing the rest of the diff, use `chezmoi apply` to deploy the
remaining dotfiles. This includes personal Git, Fish, editor and desktop
settings. A future full apply can replace `~/.packages` with the shared list.
The two commands read the checkout directly, so keep it available.

### Packages and profiles

| Profile | Default session | Kernel and input |
| --- | --- | --- |
| `desktop` | Hyprland | Stock Linux |
| `surface-dualboot` | GNOME | Stock fallback, Linux Surface and iptsd |
| `surface-linux` | GNOME | Same Surface packages |

Surface Pro models default to `surface-dualboot` even on Linux-only systems.
Other machines default to `desktop`. Profiles select packages only. They do
not modify disks or boot settings. Use `--session gnome` or `--session hyprland`
to override the session. The preview uses the current machine's CPU and
installed packages even when comparing another profile.

For Surface hardware, first follow the [Linux Surface Arch repository setup](https://github.com/linux-surface/linux-surface/wiki/Installation-and-Setup#arch-linux)
to verify the signing key, enable the repository and update package databases.
Keep the stock kernel available. For AUR packages, install yay if needed.
Review the PKGBUILD and build it as a regular user.

```bash
build_dir=$(mktemp -d)
git clone https://aur.archlinux.org/yay.git "$build_dir/yay"
cd "$build_dir/yay"
```

After reviewing the build files, run `makepkg -si`. Then preview the selection and repeat it with `--install`.

```bash
dotsetup --with drawing --with presentations
dotsetup --with drawing --with presentations --install
```

The installer requests only missing packages through yay with normal prompts.
It skips the local build output `yay-debug`. Review AUR changes and package
replacements. A standalone Rnote binary in `~/.local/bin` can shadow a packaged
copy. To keep the standalone copy, omit the drawing group and install only
the other drawing apps you need.

Select GPU drivers for your hardware. On a new GNOME install, enable GDM with
`sudo systemctl enable gdm.service`. For Hyprland, choose a login manager or
start the session manually. Do not enable multiple display managers.

After installing a new Surface kernel, regenerate GRUB with
`sudo grub-mkconfig -o /boot/grub/grub.cfg`. Reboot, check `uname -r`, and
test stock touch and pen input before considering the optional override.

### GNOME preferences

From your logged-in GNOME session, run `dotsetup gnome`, then
`dotsetup gnome --apply` if the preview looks right. It uses 11 selected
keys from `dot_gnome_dconf` covering clock format, appearance, battery
percentage, Caps Lock as Escape, tap-to-click and workspace shortcuts.
Review keyboard options particularly carefully because the entire
`xkb-options` list is one setting. Display scaling, keyboard layouts,
application history, extensions and recent files are left alone.

Each write saves the previous values of changed keys in a private JSON file
under `$XDG_STATE_HOME/dotsetup` (normally `~/.local/state/dotsetup`). Use
the printed filename to preview and apply a rollback.

```bash
dotsetup gnome --restore "$backup"
dotsetup gnome --restore "$backup" --apply
```

### Hyprland

The templates in `dot_config/hypr` detect the Surface Pro through Linux DMI.
The Surface uses its internal display and the saved 1080p DP-2 arrangement.
The desktop uses preferred modes on DP-1 and DP-2. Both have an automatic
fallback for unknown monitors. Hyprpaper uses
`~/Pictures/wallpapers/swirls.jpg` when present. Supply the image separately
and reapply the template if you add it later.

```bash
chezmoi diff ~/.config/hypr/hyprland.conf ~/.config/hypr/hyprpaper.conf
chezmoi apply ~/.config/hypr/hyprland.conf ~/.config/hypr/hyprpaper.conf
Hyprland --verify-config -c ~/.config/hypr/hyprland.conf
```

### Surface Pro 8 pen

Run `dotsetup stylus` first. This checks the archived files, the x86_64
Surface Pro 8, its 045E:0C37 controller and the active iptsd service.
The custom V4 build estimates very light contact. Close hovering can
register as a press. Other models should stay on the stock driver.

Run `dotsetup stylus --apply` only after testing stock input. It requests sudo
when changes are needed, backs up an existing libinput file before appending
the calibration, and runs the saved driver installer. A driver change restarts
the matching touch service. Conflicting calibrations stop the setup.
An already matching installation is left running.

To return to the stock driver, run
`sudo /usr/local/libexec/sp8-pen-v4/uninstall`. To undo calibration, remove
only the section named `Surface Pro 8 IPTSD stylus light contact` from
`/etc/libinput/local-overrides.quirks` and reboot. See the
[driver backup and rebuild guide](.surface/iptsd-v4/README.md).

### Storage and maintenance

The timer checks the root filesystem five minutes after activation and
daily while active. Below 20% free space it sends a desktop notification.
No cache files are automatically deleted.

```bash
systemctl --user list-timers dotcheck.timer
systemctl --user disable --now dotcheck.timer  # optional
```

### Optional cache cleanup

Close VS Code, Slack and Discord before running the cleanup. Preview first.

```bash
dotsetup clean
dotsetup clean --apply
```

Only `Cache`, `Code Cache` and `GPUCache` under those three application
directories in `~/.config` are eligible. VS Code also includes `CachedData`
and `CachedExtensionVSIXs` (downloaded installers). The command skips
detected running apps, linked cache directories and mounts. It leaves
profiles, service workers, web storage, installed extensions, Firefox,
pacman and yay alone. Applications can rebuild their caches.

Weekly cleanup is opt-in and independent of disk alerts. After deploying
the units, enable it only if you want scheduled deletion. A missed run
can execute when the timer starts.

```bash
chezmoi apply ~/.config/systemd/user/dotclean.service ~/.config/systemd/user/dotclean.timer
systemctl --user daemon-reload
systemctl --user enable --now dotclean.timer
# To stop scheduled cleanup
systemctl --user disable --now dotclean.timer
```

Firefox is the default browser. Removing a browser and its profiles is a
one-time migration, never part of cache cleanup.

### Updating the package list

Use `dotcheck` to review unclassified packages before updating the shared
list. The generator reads explicitly installed packages from pacman and
excludes hardware, session and optional groups from `package_list.py`.
Review a candidate before replacing the tracked list.

```bash
cd "$(chezmoi source-path)"
python3 package_list.py --list drawing
python3 package_list.py --list presentations
candidate=$(mktemp)
python3 package_list.py --output "$candidate"
diff -u dot_packages "$candidate"
```

Run `python3 package_list.py` without arguments only when ready to rewrite
`dot_packages`. Check the Git diff before committing.

## Installing Arch from USB

**Only for a new installation. Formatting destroys data on the selected
target.** Back up your files and verify recovery media first. For dual boot,
save the Windows recovery key and shrink Windows from Windows itself.
The installer does not resize or remove Windows. It writes GRUB files to
the selected EFI partition and can change firmware boot order.

Boot the [Arch ISO in x86_64 UEFI mode](https://wiki.archlinux.org/title/Installation_guide),
connect to the network and check the clock. Use a keyboard on the Surface.
This installer assumes unencrypted Btrfs and a system that can boot unsigned
GRUB. It does not configure Secure Boot signing, encryption or hibernation.

On the live ISO, enter the repository checkout containing `.automation/arch.py`.
Copy it from USB or clone the repository once these changes are published.
Check that Python, arch-install-scripts, btrfs-progs and dosfstools are
available. Run `lsblk -o NAME,SIZE,TYPE,FSTYPE,MODEL,MOUNTPOINTS` and identify
the target by model and capacity. Replace the example device paths below.

**Linux only, blank disk.** Choose a disk of at least 52 GiB with no partitions
or filesystem signatures. The installer creates a GPT, a 2 GiB EFI partition
and a Btrfs partition using the remaining space.

```bash
python3 .automation/arch.py --disk /dev/nvme0n1 --hostname arch-desktop
```

**Dual boot, existing GPT.** In the unallocated space, create a new,
unformatted Linux filesystem partition of at least 50 GiB. Identify the
existing FAT EFI system partition on the same drive. Both must be unmounted.
Only the new Linux partition is formatted.

```bash
python3 .automation/arch.py --root /dev/nvme0n1p6 --efi /dev/nvme0n1p1 --hostname arch-surface
```

Both examples preview only. Change the defaults with `--user` and `--timezone`
(defaults are `aditya` and `America/New_York`). The locale is en_US.UTF-8.
After reviewing, repeat the selected command with `--install` from the live
ISO as root. Verify the displayed devices again before typing the exact
format confirmation. Enter a password for the new wheel user when prompted.

The installer creates `@`, `@home`, `@root`, `@srv`, `@log`, `@cache`,
`@tmp` and `@swap` in one compressed Btrfs pool. It sets up zram, leaves
`/swap` empty, installs a stock kernel and firmware, writes fstab, configures
the user, enables NetworkManager and periodic TRIM, and installs UEFI GRUB
as `ArchLinux`. The Surface kernel comes after the first boot.

Review `/mnt/etc/fstab` and `/mnt/boot/grub/grub.cfg` before running
`umount -R /mnt` and rebooting. If a step fails, inspect the mounted system
and repair it with `arch-chroot /mnt` as appropriate. There is no automatic
rollback of disk writes. Do not repeat formatting to fix a later failure.
Use the firmware menu for Windows if GRUB does not list it.

After reboot, connect with NetworkManager and follow
[the existing-system steps](#set-up-an-existing-arch-system). For optional
Timeshift integration, install `timeshift`, `grub-btrfs` and `inotify-tools`.
Configure `grub-btrfsd` to watch Timeshift snapshots with the `-t` option,
create a test snapshot and regenerate GRUB. Verify a normal boot entry
before relying on snapshot recovery. See [Troubleshooting](Troubleshooting.md).

## Checks for contributors

```bash
python3 -B .test_setup.py
python3 -B .automation/test_arch.py
python3 -B .automation/test_clean.py
```

The tests simulate package installs and provisioning commands. A full
boot from a newly provisioned drive has not been tested.
