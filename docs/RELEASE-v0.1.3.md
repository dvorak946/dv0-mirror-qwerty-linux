## DV0 Mirror QWERTY v0.1.3 (experimental)

Native one-handed Mirror QWERTY input for Linux Mint/Cinnamon.

### Changes
- Fixed stale modifier and mirror state during suspend/resume and disconnect.
- Restored native modifier + Caps Lock handling.
- Improved multi-keyboard and service failure recovery.
- Added regression tests: 51 tests, 10,240 mapping/modifier cases, and 20,000 randomized input steps.

### Install
Download the DEB asset and run `sudo apt install ./dv0-mirror-qwerty_0.1.3_all.deb` in its directory. Launch Mirror QWERTY from the menu. Existing versions can be upgraded after quitting the tray; no reboot is required.

### Important
Experimental release. Caps Lock/Num Lock LEDs are not synchronized. Test on both internal and external keyboards before enabling autostart. Press both Shift keys + Esc for emergency stop. See README and the audit document for limits.
