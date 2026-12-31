# DV0 Mirror QWERTY for Linux

A lightweight, native Linux keyboard remapper designed for one-handed typing on a familiar QWERTY keyboard. Hold Space to access the mirrored half of the keyboard; release an unused Space key to insert a normal space.

**Current release: v0.1.3 (experimental).** Tested on Linux Mint Cinnamon during development. Automated tests cover the event engine and simulated devices, but hardware and desktop compatibility are not guaranteed.

## How it works

```text
Physical QWERTY       While holding Space
1234567890           0987654321
qwertyuiop           poiuytrewq
asdfghjkl;           ;lkjhgfdsa
zxcvbnm,./           /.,mnbvcxz
```

| Input | Action |
| --- | --- |
| Tap Space | Normal space on release |
| Hold Space + mapped key | Mirror key |
| Caps Lock | Backspace |
| Space + Caps Lock | Enter |
| Left/Right Shift + Caps Lock | Toggle native Caps Lock |
| Ctrl + Space | Suspend / resume |
| Left Shift + Right Shift + Esc | Emergency stop |

Shift, Ctrl, Alt and Super are supported for mirrored keys. For a mirrored Ctrl shortcut, press Space **before** Ctrl: Ctrl + Space in the opposite order is reserved for suspend/resume.

## Installation

Target system: Linux Mint 22.2 Cinnamon with Python 3, systemd, evdev and Ayatana AppIndicator. Other Debian/Ubuntu-based desktops may work but have not been validated.

Download the DEB from this repository's Releases page, then install from the download directory:

```sh
sudo apt install ./dv0-mirror-qwerty_0.1.3_all.deb
```

Launch **Mirror QWERTY** from the application menu. A system tray icon appears. The service starts idle at installation; launching the tray enables remapping. Start on login is off by default.

The tray lets you suspend, resume, stop remapping, enable automatic startup, or quit. In Suspended mode typing is normal, but Ctrl + Space remains reserved. Stop and Quit release the physical keyboard devices.

## Recovery and uninstall

If the keyboard behaves unexpectedly, use both Shift keys + Esc, or stop the service:

```sh
sudo systemctl stop dv0-mirror-qwerty.service
```

Restart the service only when you are ready to test again:

```sh
sudo systemctl start dv0-mirror-qwerty.service
```

To uninstall, disable Start on login and quit the tray first:

```sh
sudo apt remove dv0-mirror-qwerty
```

## Build and test

From the repository root:

```sh
python3 -m unittest discover -s tests -v
sh scripts/build-deb.sh
```

The built DEB and SHA-256 checksum appear under `dist/`. The test suite can run without access to a physical keyboard. The optional XKB test requires libxkbcommon and the US XKB keymap.

## Implementation

- Python event state machine and evdev/uinput backend.
- systemd service for privileged access to input devices.
- GTK 3 / Ayatana AppIndicator system tray.
- Native DEB package, including install/uninstall lifecycle scripts.
- No network dependency at runtime, telemetry, or typed-text logging.

The service receives raw input globally to remap keys. Review the source and test on a local desktop before enabling autostart. It uses local session checks and a heartbeat to release keyboards if the controlling tray disappears.

## Known limitations

- Caps Lock / Num Lock LEDs on physical keyboards are not yet synchronized.
- Mapping is based on US QWERTY key positions; other layouts may differ.
- Space-on-release can cause unintended mirroring if the next character is pressed before Space is released. This is inherent in the original interaction design.
- Alt/Super combinations and hybrid input device behavior need desktop-specific hardware validation.
- Hardware key rollover/ghosting cannot be fixed by software.
- Other remappers may conflict with access to the same device.

See [the v0.1.3 audit](docs/AUDIT-0.1.3.md) for the detailed manual regression checklist.

## Credits

The Linux implementation was independently written for the Mirror QWERTY interaction pattern used by an existing AutoHotkey script, whose comments thank Chris. The original Windows script and executable are not redistributed in this repository.

## License

The independently written Linux port is distributed under the [MIT License](LICENSE). This license does not apply to the original Windows AutoHotkey script or executable, which are not included.
