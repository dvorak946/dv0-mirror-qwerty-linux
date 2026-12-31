"""Device selection and non-key event forwarding, independent of evdev."""
from engine import MIRROR, CAPS, ENTER, BACKSPACE, SPACE

EV_SYN, EV_KEY, EV_REL, EV_ABS, EV_SW = 0, 1, 2, 3, 5
SYN_REPORT, SYN_MT_REPORT, SYN_DROPPED = 0, 2, 3
PREFIX = 'dv0 Mirror QWERTY virtual'
REQUIRED_KEYS = {16, 30, 44, SPACE, ENTER}  # Q, A, Z, Space, Enter
RAW_TYPES = (EV_REL, EV_ABS, EV_SW)

def virtual_capabilities(name, caps):
    """Exclude own virtual device and pointer-only endpoints; keep hybrid axes.

    caps must be obtained with absinfo=True, so absolute axis calibration
    (AbsInfo) is preserved verbatim when creating the virtual device.
    """
    keys = set(caps.get(EV_KEY, ()))
    if name.startswith(PREFIX) or not REQUIRED_KEYS <= keys:
        return None
    result = {EV_KEY: sorted(keys | set(MIRROR) | {CAPS,ENTER,BACKSPACE,SPACE})}
    for kind in RAW_TYPES:
        if kind in caps and caps[kind]:
            result[kind] = list(caps[kind])
    return result

def relay_non_key(ui, event):
    """Forward non-key input from a grabbed hybrid device unchanged.

    Return False on SYN_DROPPED: caller must release all grabs to avoid
    retaining an inconsistent keyboard or pointer state.
    """
    if event.type in RAW_TYPES:
        ui.write(event.type, event.code, event.value)
    elif event.type == EV_SYN:
        if event.code == SYN_DROPPED:
            return False
        if event.code == SYN_REPORT:
            ui.syn()
        elif event.code == SYN_MT_REPORT:
            ui.write(EV_SYN, SYN_MT_REPORT, event.value)
    # EV_MSC scan codes and LED/repeat output metadata are intentionally not
    # echoed: remapped key codes no longer necessarily match scan codes.
    return True
