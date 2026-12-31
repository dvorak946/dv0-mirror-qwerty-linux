"""Pure key-event state machine. Does not read, log or store typed text."""
from collections import defaultdict
# Linux input-event codes (linux/input-event-codes.h).
ESC, SPACE, CAPS, ENTER, BACKSPACE = 1, 57, 58, 28, 14
CTRL = {29, 97}
LEFT_SHIFT = 42
SHIFT = {LEFT_SHIFT, 54}
ALT = {56, 100}
SUPER = {125, 126}
MODIFIERS = CTRL | SHIFT | ALT | SUPER
# Physical positions on the original US QWERTY keyboard.
PAIRS = [(2,11),(3,10),(4,9),(5,8),(6,7),
         (16,25),(17,24),(18,23),(19,22),(20,21),
         (30,39),(31,38),(32,37),(33,36),(34,35),
         (44,53),(45,52),(46,51),(47,50),(48,49)]
MIRROR = {a:b for pair in PAIRS for a,b in (pair,pair[::-1])}

class Engine:
    def __init__(self, emit):
        self.emit = emit
        self.active = True
        self.routes = {}
        self.spaces = {}
        self.output_down = defaultdict(set)
        self.emergency = False

    def set_active(self, active):
        if self.active != active:
            # An in-flight mirror chord belongs to the old mode. Quarantine
            # it until release, so neither stale repeats nor a held Space
            # can reactivate the previous layer after suspend/resume.
            self.spaces.clear()
            for key, (kind, _) in tuple(self.routes.items()):
                if kind in ('space', 'tap', 'plain_tap'):
                    self.routes[key] = ('ignore', None)
            self.active = active

    def send(self, device, code, value):
        keys = self.output_down[device]
        if value == 1:
            if code in keys:
                self.emit(device, code, 2)
                return
            keys.add(code)
        elif value == 0:
            if code not in keys:
                return
            keys.remove(code)
        elif code not in keys:
            return
        self.emit(device, code, value)

    def tap(self, device, code):
        # Avoid releasing a key that is already held, even on another
        # keyboard. Prefer a repeat on that virtual device.
        for held_device, keys in self.output_down.items():
            if code in keys:
                self.send(held_device, code, 2)
                return
        self.send(device, code, 1)
        self.send(device, code, 0)

    def plain_tap(self, device, code):
        # AHK's original Send {Enter} does not implicitly preserve held
        # modifiers, unlike the explicit modifier list for mirrored keys.
        # Preserve the physical routes and restore the modifiers afterward.
        held = [(d, k) for d, keys in self.output_down.items()
                for k in sorted(keys & MODIFIERS)]
        released = []
        try:
            for d, k in held:
                self.send(d, k, 0)
                released.append((d, k))
            self.tap(device, code)
        finally:
            for d, k in released:
                self.send(d, k, 1)

    def event(self, device, code, value):
        key = (device, code)
        if value == 0:
            route = self.routes.pop(key, None)
            if route is None:
                return
            kind, target = route
            if kind == 'space':
                used = self.spaces.pop(key, True)
                if not used and self.active:
                    self.tap(device, SPACE)
            elif kind == 'pass':
                self.send(device, target, 0)
            return
        if value == 2:
            route = self.routes.get(key)
            if route:
                kind, target = route
                if kind == 'tap':
                    self.tap(device, target)
                elif kind == 'plain_tap':
                    self.plain_tap(device, target)
                elif kind == 'pass':
                    self.send(device, target, 2)
            return
        if value != 1 or key in self.routes:
            return

        pressed = {k[1] for k in self.routes}
        if code == ESC and SHIFT <= pressed:
            self.routes[key] = ('ignore', None)
            self.emergency = True
            return
        if code == SPACE and CTRL & pressed:
            self.routes[key] = ('ignore', None)
            self.set_active(not self.active)
            return
        if self.active and code == SPACE:
            self.routes[key] = ('space', None)
            self.spaces[key] = False
            return
        # The source AHK hotkey CapsLock::Send BackSpace is not wildcard:
        # modifier + CapsLock should retain its native function. In particular
        # either Shift toggles Caps Lock; Space + Caps Lock still wins.
        if self.active and code == CAPS and pressed & MODIFIERS and not self.spaces:
            if pressed & SHIFT and not pressed & (CTRL | ALT | SUPER):
                self.routes[key] = ('ignore', None)  # one toggle, no repeat
                self.tap(device, CAPS)
            else:
                self.routes[key] = ('pass', CAPS)
                self.send(device, CAPS, 1)
            return
        if self.active and (code == CAPS or (self.spaces and code in MIRROR)):
            if self.spaces:
                target = ENTER if code == CAPS else MIRROR[code]
                for space in self.spaces:
                    self.spaces[space] = True
            else:
                target = BACKSPACE
            if target == ENTER and code == CAPS:
                self.routes[key] = ('plain_tap', target)
                self.plain_tap(device, target)
            else:
                self.routes[key] = ('tap', target)
                self.tap(device, target)
            return
        self.routes[key] = ('pass', code)
        self.send(device, code, 1)

    def detach(self, device):
        # State must be forgotten even if the virtual device disappeared
        # before we could deliver releases, and all releases are attempted.
        down = self.output_down.pop(device, set())
        for key in tuple(self.routes):
            if key[0] == device:
                del self.routes[key]
                self.spaces.pop(key, None)
        error = None
        for code in sorted(down):
            try:
                self.emit(device, code, 0)
            except OSError as exc:
                error = exc
        if error is not None:
            raise error
