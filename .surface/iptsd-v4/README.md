# Surface Pro 8 stylus backup

The saved Arch Linux x86-64 binary matches the installed V4 build. It estimates
light contact from the pen position signal when pressure is zero. V4 starts
at 475,000 and releases below 450,000. Close hovering may still register a
press. The launcher selects V4 only for the 045E:0C37 controller and uses
the distribution driver for other devices.

This directory stays in the chezmoi source repository. Use `dotsetup stylus` to preview and `dotsetup stylus --apply` to install after testing stock input. The manual steps below are an alternative.

## Restore on a fresh system

Install the stock iptsd package and confirm touch works first. From a terminal
on the Surface, verify the files and check that the binary loads.

```bash
cd "$(chezmoi source-path)/.surface/iptsd-v4"
sha256sum -c SHA256SUMS
./iptsd --help
./install-v4 check
```

The saved libinput pressure range of 12:4 allows the estimated pressure
of 41/4096 to register. If /etc/libinput/local-overrides.quirks exists,
merge just the saved section into it using sudoedit, avoiding duplicates.
If the file is absent, create it with the following commands.

```bash
sudo install -d /etc/libinput
sudo install -m644 local-overrides.quirks /etc/libinput/local-overrides.quirks
```

Install the driver after the checks pass. This restarts touch and pen input.

```bash
sudo ./install-v4
```

The installer places a copy in /usr/local/libexec/sp8-pen-v4 and adds a
systemd override for iptsd@.service. The package manager continues to own
/usr/bin/iptsd. The custom copy needs separate updates.

## Roll back

```bash
sudo /usr/local/libexec/sp8-pen-v4/uninstall
```

This keeps the libinput adjustment. For stock sensitivity, also remove the
saved section from /etc/libinput/local-overrides.quirks and reboot.

## Rebuild

The source archive is a git archive of [iptsd v3.1.0](https://github.com/linux-surface/iptsd/tree/a83bc1232f7096f8b33b50fdbda249cd640de670).
Use GCC, Meson, Ninja, pkg-config and patch. Meson may download dependencies.
Run as a regular user.

```bash
backup="$(chezmoi source-path)/.surface/iptsd-v4"
mkdir -p ~/build
cd "$(mktemp -d ~/build/iptsd.XXXXXX)"
tar -xf "$backup/iptsd-3.1.0.tar.gz"
patch -p1 < "$backup/light-touch.patch"
meson setup build --prefix=/usr -Ddebug_tools=[] -Db_lto=false -Ddebug=false -Dwerror=false
ninja -C build -j2 src/iptsd
build/src/iptsd --help
sha256sum build/src/iptsd
```

The installer pins the archived binary's SHA-256. If a rebuild differs,
review and test it first. Copy install-v4 beside the rebuilt iptsd and
update the hash in that copy before installing. Keep the original backup intact.
The included test-light.cpp exercises synthetic pen samples across profiles.
