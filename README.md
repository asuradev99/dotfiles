# Arch desktop and Surface Pro dotfiles

```text
Where are you starting?
│
├── Already using these dotfiles
│   ├── Check this machine      → dotcheck
│   ├── Compare packages        → dotsetup
│   └── Find disposable caches  → dotsetup clean
│
├── Arch is installed
│   └── Set up chezmoi → choose packages → configure the desktop
│
└── Booting from USB
    ├── Blank disk             → create a new GPT
    └── Keeping Windows        → reuse EFI and prepare a Linux partition
```

[Commands](#commands) · [Existing Arch](#set-up-an-existing-arch-system) · [Packages](#packages-and-profiles) · [GNOME](#gnome-preferences) · [Hyprland](#hyprland) · [Pen](#surface-pro-8-pen) · [Storage](#storage-and-maintenance) · [USB install](#installing-arch-from-usb)

## Commands

The middle column is read-only. Run a command in the last column only after reviewing the preview.

| Task | Check or preview | Make changes |
| --- | --- | --- |
| Disk, packages and touch | `dotcheck` | [Enable disk alerts](#disk-alerts) |
| Base packages | `dotsetup` | `dotsetup --install` |
| Add drawing apps | `dotsetup --with drawing` | Repeat with `--install` |
| Add presentation tools | `dotsetup --with presentations` | Repeat with `--install` |
| GNOME settings | `dotsetup gnome` | `dotsetup gnome --apply` |
| Surface Pro 8 pen | `dotsetup stylus` | `dotsetup stylus --apply` |
| App caches | `dotsetup clean` | `dotsetup clean --apply` |
| Managed files | `chezmoi diff` | `chezmoi apply` |

## Set up an existing Arch system

Use Bash as your regular user. Keep the checkout available because both commands read it directly.

### 1. Get the tools

```bash
sudo pacman -Syu --needed git base-devel chezmoi python libnotify
```

**First checkout only** — skip this if chezmoi already points to this repository.

```bash
chezmoi init https://github.com/asuradev99/dotfiles.git
```

### 2. Preview the checkout

```bash
cd "$(chezmoi source-path)"
python3 -B .setup.py
chezmoi diff
```

```text
chezmoi source
├── .setup.py                  Package selection
├── .automation/               Installer, GNOME, stylus and cleanup scripts
├── .surface/iptsd-v4/         Saved pen driver and calibration
├── dot_local/bin/             → ~/.local/bin/dotsetup and dotcheck
├── dot_config/
│   ├── systemd/user/          → Disk alerts and optional cleanup
│   ├── hypr/                  → Machine-specific display settings
│   └── mimeapps.list          → Firefox as the default browser
├── dot_gnome_dconf            Source for selected GNOME preferences
└── dot_packages               → ~/.packages
```

### 3. Deploy just the commands and disk alert

```bash
mkdir -p ~/.local/bin ~/.config/systemd/user
chezmoi apply ~/.local/bin/dotsetup ~/.local/bin/dotcheck \
  ~/.config/systemd/user/dotcheck.service ~/.config/systemd/user/dotcheck.timer
dotsetup
dotcheck
```

If your shell cannot find the commands, use `~/.local/bin/dotsetup` and `~/.local/bin/dotcheck`.

### 4. Apply the remaining dotfiles

Review Git, Fish, editor and desktop settings first. A full apply can replace your current `~/.packages`.

```bash
chezmoi diff
chezmoi apply
```

## Packages and profiles

```text
dotsetup
├── Shared packages                         dot_packages
├── Hardware detected on this machine
│   ├── Surface Pro → surface-dualboot      GNOME + linux-surface + iptsd
│   └── Other       → desktop               Hyprland + stock Linux
├── Optional overrides
│   ├── --profile surface-linux             Same packages as surface-dualboot
│   └── --session gnome | hyprland          Override the default session
└── Optional apps
    ├── --with drawing                      Inkscape, Krita, Rnote, Xournal++
    └── --with presentations                LibreOffice Fresh, Typst
```

**Profiles only select packages.** They leave disks and boot settings alone. Surface Pro defaults to `surface-dualboot` even if Windows is absent.

### Preview a different setup

Comparisons use the current CPU and installed packages.

```bash
dotsetup --profile desktop
dotsetup --profile surface-linux --session hyprland
dotsetup --with drawing --with presentations
```

### Before installing

- **Surface** — follow the [Linux Surface Arch repository setup](https://github.com/linux-surface/linux-surface/wiki/Installation-and-Setup#arch-linux). Verify the signing key, enable the repository and update package databases. Keep the stock kernel as a fallback.
- **Standalone Rnote** — check `~/.local/bin/rnote`. It can take precedence over the packaged version. To keep just the standalone copy, omit `--with drawing` and install the other drawing apps individually.
- **AUR** — if yay is missing, clone it as your regular user.

```bash
build_dir=$(mktemp -d)
git clone https://aur.archlinux.org/yay.git "$build_dir/yay"
cd "$build_dir/yay"
```

Review the PKGBUILD and other build files before running `makepkg -si`.

### Install the selection you previewed

```bash
dotsetup --with drawing --with presentations --install
```

```text
Selected packages
   − installed packages
   − yay-debug (local build output)
   ↓
Missing packages → yay prompts → review builds and replacements
```

### Finish the session setup

| Machine or session | Next step |
| --- | --- |
| All machines | Select GPU drivers for the hardware. Enable only one display manager. |
| New GNOME install | `sudo systemctl enable gdm.service` |
| Hyprland | Choose a login manager or start the session manually. |
| New Surface kernel | Regenerate GRUB, reboot, check the kernel and test stock touch and pen input. |

```bash
# After installing the Surface kernel
sudo grub-mkconfig -o /boot/grub/grub.cfg
```

After reboot, run `uname -r` and `dotcheck`.

## GNOME preferences

Run from your logged-in GNOME session.

```text
dot_gnome_dconf
├── Restore 11 selected keys
│   ├── Interface     Clock, appearance, animations, hot corners, battery
│   ├── Keyboard      Caps Lock as Escape
│   ├── Touchpad      Tap to click
│   └── Workspaces    Super+J and Super+K
└── Leave unchanged
    ├── Display scaling and keyboard layouts
    ├── Extensions
    └── Application history and recent files
```

**Check the keyboard preview.** GNOME stores all `xkb-options` in one list. Applying the saved list can replace other custom options.

```bash
dotsetup gnome
dotsetup gnome --apply
```

### Undo a GNOME change

Each write saves the previous values of changed keys in a private JSON file under `$XDG_STATE_HOME/dotsetup`, usually `~/.local/state/dotsetup`.

Use the exact backup path printed by the command.

```bash
read -r -p "Backup file path: " backup
dotsetup gnome --restore "$backup"
dotsetup gnome --restore "$backup" --apply
```

## Hyprland

```text
dot_config/hypr/ → Linux DMI model
├── Surface Pro
│   ├── eDP-1    Internal display, preferred mode
│   ├── DP-1     Preferred mode
│   └── DP-2     1920×1080 above the main display
├── Desktop
│   └── DP-1 and DP-2 use preferred modes
└── Both
    ├── Unknown monitors use automatic placement
    └── Hyprpaper uses ~/Pictures/wallpapers/swirls.jpg if present
```

Supply the wallpaper separately. Reapply the template if you add it later.

```bash
chezmoi diff ~/.config/hypr/hyprland.conf ~/.config/hypr/hyprpaper.conf
chezmoi apply ~/.config/hypr/hyprland.conf ~/.config/hypr/hyprpaper.conf
Hyprland --verify-config -c ~/.config/hypr/hyprland.conf
```

## Surface Pro 8 pen

**Test stock touch and pen input first.** The optional V4 build estimates light contact. Close hovering can register as a press.

```bash
dotsetup stylus
```

```text
Check model, controller, archived files and active iptsd service
├── Other model or controller      → Stay on the stock driver
├── Conflicting calibration        → Stop and review the existing file
├── V4 and calibration match       → Keep the service running
└── Supported hardware needs work  → Review the proposed changes
    ├── x86_64 Surface Pro 8
    └── Controller 045E:0C37
```

### Apply the override

```bash
dotsetup stylus --apply
```

- Requests sudo when changes are needed.
- Backs up an existing libinput file before appending calibration.
- Restarts the matching touch service when changing the driver.

### Return to stock

1. Remove the driver override with `sudo /usr/local/libexec/sp8-pen-v4/uninstall`.
2. For stock sensitivity, remove only the section named `Surface Pro 8 IPTSD stylus light contact` from `/etc/libinput/local-overrides.quirks`.
3. Reboot and test the pen.

[Driver backup, manual restore and rebuild instructions](.surface/iptsd-v4/README.md)

## Storage and maintenance

```text
User timers
├── dotcheck.timer    5 minutes after activation, then daily
│   └── Below 20% free on / → send a desktop notification
└── dotclean.timer    Weekly, opt-in
    └── Delete eligible caches for closed apps
```

### Disk alerts

Alerts never delete files. You can enable them independently of cleanup.

```bash
dotsetup --enable-alerts
systemctl --user list-timers dotcheck.timer
```

To stop alerts, run `systemctl --user disable --now dotcheck.timer`.

### Optional cache cleanup

Close VS Code, Slack and Discord. Preview the eligible directories and sizes.

```bash
dotsetup clean
```

```text
~/.config/
├── Code/       Cache, Code Cache, GPUCache, CachedData, CachedExtensionVSIXs
├── Slack/      Cache, Code Cache, GPUCache
└── discord/    Cache, Code Cache, GPUCache
```

| Skipped | Preserved |
| --- | --- |
| Detected running apps | Profiles, web storage and service workers |
| Linked cache directories and mounts | Installed extensions, Firefox, pacman and yay |

To delete the eligible caches, run `dotsetup clean --apply`. Apps can rebuild them. VS Code’s cached VSIX files are downloaded installers.

### Schedule weekly cleanup

**Optional deletion.** A missed run can execute as soon as the timer starts.

```bash
chezmoi apply ~/.config/systemd/user/dotclean.service ~/.config/systemd/user/dotclean.timer
systemctl --user daemon-reload
systemctl --user enable --now dotclean.timer
```

To stop scheduled deletion, run `systemctl --user disable --now dotclean.timer`.

### Updating the package list

```text
Explicitly installed packages             pacman -Qqe
   − hardware and peripherals
   − desktop sessions
   − optional drawing and presentation apps
   ↓
Candidate shared list → review diff → update dot_packages
```

Use `dotcheck` to spot unclassified packages. Adjust the groups in [package_list.py](package_list.py) before generating a candidate.

```bash
cd "$(chezmoi source-path)"
python3 package_list.py --list drawing
python3 package_list.py --list presentations
candidate=$(mktemp)
python3 package_list.py --output "$candidate"
diff -u dot_packages "$candidate"
```

Only when ready to rewrite the tracked list, run `python3 package_list.py` without arguments. Review `git diff -- dot_packages` before committing.

## Installing Arch from USB

> **New installations only. Formatting destroys data on the selected target.**
> Disk writes have no automatic rollback. Provisioning has been simulated.
> A full boot from a newly provisioned drive remains untested.

### 1. Prepare the live environment

- [ ] Back up files and verify recovery media.
- [ ] Keeping Windows? Save its recovery key and shrink Windows from within Windows.
- [ ] Boot the [Arch ISO in x86_64 UEFI mode](https://wiki.archlinux.org/title/Installation_guide). Attach a keyboard on the Surface.
- [ ] Connect to the network and check the clock.
- [ ] Confirm the system can boot unsigned GRUB. This installer uses unencrypted Btrfs and does not set up Secure Boot signing or hibernation.
- [ ] Copy the checkout from USB or clone a revision containing [the installer](.automation/arch.py).
- [ ] Enter the checkout and verify Python, arch-install-scripts, btrfs-progs and dosfstools are available.

Identify the target by **model and capacity**. Replace all example paths below.

```bash
lsblk -o NAME,SIZE,TYPE,FSTYPE,MODEL,MOUNTPOINTS
```

### 2. Choose one layout

```text
A. Linux only                          B. Keep Windows
Blank disk ≥ 52 GiB                    Existing GPT disk
│                                      │
├── New EFI       2 GiB, FAT32         ├── Existing FAT EFI    Reuse
└── New Btrfs     Remaining space      ├── Windows partitions  Keep
                                       └── New Linux ≥ 50 GiB  Format as Btrfs
```

**A · Linux only** — the disk must have no partitions or filesystem signatures.

```bash
python3 .automation/arch.py --disk /dev/nvme0n1 --hostname arch-desktop
```

**B · Keep Windows** — create an unformatted Linux filesystem partition in the unallocated space first. Select the existing EFI partition on the same disk. Both must be unmounted.

```bash
python3 .automation/arch.py --root /dev/nvme0n1p6 --efi /dev/nvme0n1p1 \
  --hostname arch-surface
```

The installer formats only the new Linux partition in layout B. It writes GRUB files to the existing EFI partition and can change firmware boot order. It never shrinks Windows.

### 3. Review and confirm

Both examples **preview only**.

| Setting | Default | Change with |
| --- | --- | --- |
| Username | `aditya` | `--user` |
| Time zone | `America/New_York` | `--timezone` |
| Locale | `en_US.UTF-8` | Fixed in the installer |

1. Check the preview against `lsblk`.
2. As root on the live ISO, repeat your chosen command with `--install`.
3. Verify the displayed devices again before typing the exact `FORMAT` confirmation.
4. Enter a password for the new wheel user when prompted.

### 4. Inspect the installed system

```text
EFI partition → /boot/efi → GRUB entry: ArchLinux

Btrfs pool    → shared free space, zstd compression
├── @         → /
├── @home     → /home
├── @root     → /root
├── @srv      → /srv
├── @log      → /var/log
├── @cache    → /var/cache
├── @tmp      → /tmp
└── @swap     → /swap       Empty, swap uses zram

Base system
├── Stock Linux kernel, firmware and CPU microcode where detected
├── fstab, user account and sudo access
├── NetworkManager and periodic TRIM
└── Surface kernel added after first boot
```

Check both files before unmounting.

```bash
cat /mnt/etc/fstab
less /mnt/boot/grub/grub.cfg
```

```text
Did installation finish successfully?
├── No  → Keep the system mounted. Inspect the failure.
│         Use arch-chroot /mnt for repairs where appropriate.
│         Never repeat formatting to repair a later step.
└── Yes → umount -R /mnt → reboot → connect with NetworkManager
```

Continue with [existing Arch setup](#set-up-an-existing-arch-system). If GRUB omits Windows, use the firmware boot menu.

### Optional Timeshift snapshots

1. Install `timeshift`, `grub-btrfs` and `inotify-tools`.
2. Configure `grub-btrfsd` to watch Timeshift snapshots with `-t`.
3. Create a test snapshot and regenerate GRUB.
4. Verify a normal boot entry before relying on snapshot recovery.

[Troubleshooting and boot recovery](Troubleshooting.md)

## Checks for contributors

```bash
python3 -B .test_setup.py
python3 -B .automation/test_arch.py
python3 -B .automation/test_clean.py
```

These tests simulate package installation and provisioning, and exercise cleanup in a temporary directory.
