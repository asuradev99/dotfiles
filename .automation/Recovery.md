# ArchRecovery console

Choose ArchRecovery in the UEFI boot menu. Use the separate root password.
These tools have no automatic restore action. Network access is optional.
To enable it for this session run systemctl start NetworkManager, then nmtui.

1. Run lsblk -f and findmnt /. Confirm / is the ext4 ArchRecovery volume.
   Identify the installed Btrfs UUID and the FAT EFI partition separately.
2. Inspect the Btrfs top level without replaying the log. Replace UUID-HERE.
   Stop if any command fails. Leave /mnt unmounted before using Timeshift.

    mount -o ro,nologreplay,subvolid=5 UUID=UUID-HERE /mnt
    btrfs subvolume list /mnt
    cat /mnt/@/etc/fstab
    umount /mnt

3. For rollback, inspect timeshift --help. Use --btrfs and --snapshot-device
   with the verified Linux device to list snapshots. Choose a pre-update
   snapshot and review interactive restore targets. Keep @home excluded
   and map the existing EFI partition to /boot/efi. Stop if the proposed
   target includes ArchRecovery, Windows or any format operation. Back up
   recent data before proceeding. Avoid reinstalling the bootloader for
   package-only recovery.
4. For manual repair, mount the installed @ at /mnt, then the separate
   subvolumes from its fstab and EFI at /mnt/boot/efi. Verify findmnt -R /mnt
   before arch-chroot /mnt. Do not regenerate GRUB while booted into a snapshot.
5. Exit any chroot, unmount what you mounted, reboot into normal Arch and
   check findmnt -no FSROOT / for /@.

This environment shares the physical disk and EFI partition. Keep an external
backup and a tested live USB for disk or EFI failure.
