# Changelog

## v0.1.3 — Experimental

- Fix stale mirror repeats and Space state after suspend/resume.
- Clear input state after disconnect even when virtual release fails.
- Restore native modifier + Caps Lock behavior, including both Shift keys.
- Send plain Enter for Space + Caps Lock.
- Improve multi-keyboard collision handling and device handover.
- Exclude third-party virtual keyboard endpoints.
- Stop remapping on forwarding errors; allow tray quit when service is unavailable.
- 51 automated tests, 10,240 mapping/modifier cases and 20,000 randomized input steps.

## v0.1.2

- Support Left Shift + Caps Lock to toggle native Caps Lock.
- Validate logical Caps Lock using the default US XKB keymap.

## v0.1.1

- Support mixed keyboard endpoints with relative and absolute events, including Logitech wireless receiver keyboards.
- Preserve non-key input events and log device attachment metadata.

## v0.1.0

- Initial native Linux port, with tray control, suspend/resume, emergency stop and DEB packaging.
