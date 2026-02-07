
## Timeshift

To run timeshift, use `timeshift-launcher`

## Grub boots subvolume instead of main Arch Linux Subvolume

In the bootloader, press `e` on `Arch Linux`, then remove all traces of `timeshift` and the snapshot directories, then 
boot

Once inside, [see chatgpt conversation]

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


