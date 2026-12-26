# Arch boot and Timeshift recovery

## After a bad package update

1. Try the other installed kernel in GRUB's advanced options. If it works,
   run `bootcheck --full` and verify the mounted root is `/@`.
2. A GRUB snapshot is a diagnostic boot. Check `findmnt -no FSROOT /`.
   If it shows `/timeshift-btrfs/snapshots/.../@`, record the timestamp.
   Avoid package updates, Timeshift restore and GRUB regeneration in that
   session. A writable snapshot can change as you use it. Prefer an untouched
   pre-update snapshot if available. The GRUB list can be stale.
3. For a rollback, boot a UEFI live USB with Timeshift and Btrfs support.
   Check `lsblk -f` against the installed filesystem UUID. Open Timeshift in
   Btrfs mode, select that filesystem and the pre-update snapshot, then review
   Restore. Restore only the installed root `@`. Keep `@home` excluded.
   Here, /boot lives inside @. Map the existing EFI partition at /boot/efi.
   Stop if the targets differ or formatting is proposed. Keep backups of
   recent data and avoid reinstalling GRUB for a package-only rollback.
4. Boot the normal Arch entry, then run `bootcheck --full`. Check that
   `uname -r` has a matching directory under /usr/lib/modules. Review
   /var/log/pacman.log before trying the upgrade again.

If normal Arch loops into a snapshot, press **e** on the normal entry in
GRUB. Only if the installed @ still has a working kernel and matching
initramfs, change their path prefixes to /@/boot/ on the linux and initrd
lines, including any microcode path. Keep the filesystem UUID and other
options. Retain one rootflags argument selecting subvol=@ with no subvolid.
Boot once with Ctrl+X. If unsure, use the live USB. Verify /@ before
making any persistent repairs.

## One-time checks while healthy

Run `bootcheck --full` as your user. It uses sudo only to read protected
configuration and the filesystem default. Exit 1 means warnings, 2 means
stop or incomplete checks. It inspects the first Linux entry and assumes
the regular Arch entry is first. Check the actual GRUB selection too.
Keep tested UEFI recovery media and an external backup before changes.

### Prevent duplicate root flags on the next menu refresh

Run `bootrepair --future-only` from the regular @ boot. Confirm with
`REPAIR` after the preflight checks. This mode backs up /etc/default/grub
under /etc/default/before-bootrepair.* and removes the exact manual flag
`rootflags=subvol=/@`. To undo, copy the saved grub file back to
/etc/default/grub. Neither action regenerates the menu.

The next automatic grub-btrfs refresh uses the new setting for every entry
including older snapshots. Snapshot contents stay unchanged. The upgrade
hook creates a snapshot before regenerating GRUB, so the first new snapshot
may still contain the previous generated menu. Run `bootcheck --full` after
the refresh. The Btrfs default applies to the whole filesystem. Address
that warning separately using the Btrfs default section below.

### Targeted repair for duplicated root flags

For a working normal boot with the exact manual setting
`GRUB_CMDLINE_LINUX="rootflags=subvol=/@"`, use `bootrepair` to preview.
If the checks above match, run `bootrepair --apply` as your user, outside
any update or snapshot job. Review the checks before typing `REPAIR`.

The helper saves the GRUB defaults, snapshot menu and old default ID under
/boot/grub/before-bootrepair.*. It removes the manual flag, refreshes the
snapshot menu with 41_snapshots-btrfs and checks that the same snapshot
kernels are available. It sets the filesystem default to 5 if needed and
reruns `bootcheck --full`. The saved main grub.cfg stays in place. Seeing @
twice in the running command line is expected until a future normal GRUB
regeneration and reboot.

On a detected failure the helper attempts rollback. Check the output
before rebooting. For manual undo from the same installed @, copy the
backup file grub to /etc/default/grub and grub-btrfs.cfg to
/boot/grub/grub-btrfs.cfg with `sudo cp -a`. See the default ID check
below before reversing that change. The backups share the system disk.

After a successful repair verify a normal reboot, run `bootcheck --full`
and create a fresh Timeshift snapshot. The following manual procedures
are alternatives for troubleshooting. Skip them if the helper succeeds.

### Btrfs default

Timeshift expects the filesystem default to be the top level (ID 5).
GRUB and fstab must explicitly select @ for Arch. In get-default output
read the first ID, even if the parent is shown as "top level 5".

Only proceed on this layout if bootcheck confirms the running root, fstab
and saved normal entry all explicitly select @, /boot is inside @, and
the current default points to @. Check for any other mounts relying on
the implicit default. Record the old ID. Skip the change if already ID 5.
Stop on errors or unexpected warnings.

```sh
sudo btrfs subvolume get-default /
sudo btrfs subvolume set-default 5 /
sudo btrfs subvolume get-default /
```

Verify ID 5. This affects future mounts with no explicit subvolume.
To reverse before any restore, verify the recorded ID still belongs to @
with `sudo btrfs subvolume show /` and use that ID in place of 5.
Never reuse a historical ID after a restore.

### Conflicting snapshot entries

On this Arch install, /etc/grub.d/10_linux generates the normal root flag
and 41_snapshots-btrfs supplies the snapshot flag. Do this only on the
regular @ boot. Preserve backups outside /etc/grub.d. Run each step
separately and stop on failure. Generating a test file also refreshes the
live snapshot submenu.

```sh
sudo cp -a --backup=numbered /etc/default/grub /etc/default/grub.before-repair
sudo cp -a --backup=numbered /boot/grub/grub.cfg /boot/grub/grub.cfg.before-repair
sudo cp -a --backup=numbered /boot/grub/grub-btrfs.cfg /boot/grub/grub-btrfs.cfg.before-repair
sudoedit /etc/default/grub
```

Remove only the manual rootflags=subvol=/@ token from GRUB_CMDLINE_LINUX.
If that was the only token, leave `GRUB_CMDLINE_LINUX=""`.

```sh
sudo grub-mkconfig -o /boot/grub/grub.test.cfg
bootcheck --candidate
```

Require a clean result, check that the first entry is the intended Arch
kernel and inspect the changes with
`sudo diff -u /boot/grub/grub.cfg /boot/grub/grub.test.cfg`.
If validation fails, restore the defaults and snapshot menu from the
.before-repair copies and keep the main grub.cfg unchanged.

```sh
sudo mv -T /boot/grub/grub.test.cfg /boot/grub/grub.cfg
bootcheck --full
```

Verify a normal reboot. Create a fresh Timeshift snapshot from @ so future
restores include the repaired configuration. Old snapshots retain old files.
For rollback, copy each .before-repair file over its original from a working
@ boot or from live media under the mounted installed root.

[Timeshift requirements and offline restore](https://github.com/linuxmint/timeshift#readme)
· [Arch Timeshift notes](https://wiki.archlinux.org/title/Timeshift)
· [grub-btrfs](https://github.com/Antynea/grub-btrfs)

## Working Fstab
```
# Static information about the filesystems.
# See fstab(5) for details.

# <file system> <dir> <type> <options> <dump> <pass>
# /dev/nvme0n1p5
UUID=e80da84e-2a9f-4942-86ef-36f3f706995c	/         	btrfs     	rw,noatime,compress=zstd:3,ssd,discard=async,space_cache=v2,commit=120,subvol=/@	0 0

# /dev/nvme0n1p5
UUID=e80da84e-2a9f-4942-86ef-36f3f706995c	/home     	btrfs     	rw,noatime,compress=zstd:3,ssd,discard=async,space_cache=v2,commit=120,subvol=/@home	0 0

# /dev/nvme0n1p5
UUID=e80da84e-2a9f-4942-86ef-36f3f706995c	/root     	btrfs     	rw,noatime,compress=zstd:3,ssd,discard=async,space_cache=v2,commit=120,subvol=/@root	0 0

# /dev/nvme0n1p5
UUID=e80da84e-2a9f-4942-86ef-36f3f706995c	/srv      	btrfs     	rw,noatime,compress=zstd:3,ssd,discard=async,space_cache=v2,commit=120,subvol=/@srv	0 0

# /dev/nvme0n1p5
UUID=e80da84e-2a9f-4942-86ef-36f3f706995c	/var/log  	btrfs     	rw,noatime,compress=zstd:3,ssd,discard=async,space_cache=v2,commit=120,subvol=/@log	0 0

# /dev/nvme0n1p5
UUID=e80da84e-2a9f-4942-86ef-36f3f706995c	/var/cache	btrfs     	rw,noatime,compress=zstd:3,ssd,discard=async,space_cache=v2,commit=120,subvol=/@cache	0 0

# /dev/nvme0n1p5
UUID=e80da84e-2a9f-4942-86ef-36f3f706995c	/tmp      	btrfs     	rw,noatime,compress=zstd:3,ssd,discard=async,space_cache=v2,commit=120,subvol=/@tmp	0 0

# /dev/nvme0n1p1 LABEL=SYSTEM
UUID=1C3C-5DB1      	/boot/efi 	vfat      	rw,relatime,fmask=0022,dmask=0022,codepage=437,iocharset=ascii,shortname=mixed,utf8,errors=remount-ro	0 2

# /dev/nvme0n1p4
UUID=ca5249a7-f26f-4e47-af38-c633bd280c18	none      	swap      	defaults  	0 0
```


