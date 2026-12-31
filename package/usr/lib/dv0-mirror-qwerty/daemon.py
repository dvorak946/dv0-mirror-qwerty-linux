#!/usr/bin/python3
"""Privileged input service. Idle until explicitly started by a local user."""
import json
import logging
import os
import selectors
import signal
import socket
import struct
import subprocess
import time
from evdev import InputDevice, UInput, ecodes as e, list_devices
from engine import Engine
from device_policy import PREFIX, virtual_capabilities, relay_non_key

SOCKET = '/run/dv0-mirror-qwerty/control.sock'
LOG = logging.getLogger('dv0-mirror-qwerty')

def local_active(uid):
    if uid == 0:
        return True
    try:
        sessions = subprocess.run(['loginctl','list-sessions','--no-legend','--no-pager'],
                                  capture_output=True,text=True,timeout=2,check=True).stdout
        for line in sessions.splitlines():
            fields = line.split()
            if len(fields)<2 or fields[1] != str(uid):
                continue
            p = subprocess.run(['loginctl','show-session',fields[0],'-p','Active','-p','Remote','-p','Type'],
                               capture_output=True,text=True,timeout=2,check=True).stdout
            data = dict(x.split('=',1) for x in p.splitlines() if '=' in x)
            if data.get('Active') == 'yes' and data.get('Remote') == 'no' and data.get('Type') in ('x11','wayland'):
                return True
    except (OSError, subprocess.SubprocessError):
        pass
    return False

class Service:
    def __init__(self):
        self.sel = selectors.DefaultSelector()
        self.devices = {}
        self.mode = 'stopped'
        self.owner = None
        self.engine = Engine(self.emit)
        self.running = True
        self.last_error = ''
        self.next_scan = 0
        self.next_owner_check = 0
        self.lease = 0
        self.failures = {}

    def emit(self, path, code, value):
        if path in self.devices:
            ui = self.devices[path][1]
            ui.write(e.EV_KEY,code,value)
            ui.syn()

    def attach(self, path):
        dev = ui = None
        grabbed = False
        try:
            dev = InputDevice(path)
            # Do not grab another remapper's virtual output (feedback loop).
            if dev.info.bustype == e.BUS_VIRTUAL:
                return
            caps = virtual_capabilities(dev.name, dev.capabilities(absinfo=True))
            if caps is None:
                return
            # Let already-held keys finish normally before intercepting.
            if dev.active_keys():
                return
            ui = UInput(caps,name=PREFIX,phys='dv0/mirror', bustype=e.BUS_VIRTUAL,
                        input_props=dev.input_props())
            # InputDevice was opened before UInput creation. Discard events
            # already delivered to the desktop during that setup interval.
            # Recheck held keys before grabbing to minimize handover races.
            try:
                list(dev.read())
            except BlockingIOError:
                pass
            if dev.active_keys():
                return
            dev.grab()
            grabbed = True
            if dev.active_keys():
                return
            self.sel.register(dev.fd, selectors.EVENT_READ, path)
            self.devices[path] = (dev,ui)
            LOG.info('Keyboard attached: %s (%s, bus=%d, event types=%s)',
                     dev.name, path, dev.info.bustype, sorted(caps))
            self.failures.pop(path,None)
            dev = ui = None
            self.last_error = ''
        except Exception as exc:
            # Failed device setup must not disrupt keyboards already attached.
            # Log only device metadata, never raw key events.
            self.last_error = 'Tidak dapat mengambil akses keyboard: ' + str(exc)
            if self.failures.get(path) != self.last_error:
                LOG.warning('Keyboard setup failed: %s: %s',path,self.last_error)
                self.failures[path] = self.last_error
        finally:
            if dev is not None:
                if grabbed:
                    try: dev.ungrab()
                    except OSError: pass
                dev.close()
            if ui is not None:
                ui.close()

    def detach(self,path):
        if path not in self.devices:
            return
        dev,ui = self.devices[path]
        try:
            self.engine.detach(path)
        except OSError:
            LOG.warning('Virtual keyboard disconnected; releasing device')
        finally:
            self.devices.pop(path,None)
            LOG.info('Keyboard detached: %s (%s)',dev.name,path)
            try: self.sel.unregister(dev.fd)
            except (KeyError,OSError): pass
            try: dev.ungrab()
            except OSError: pass
            dev.close()
            ui.close()

    def stop(self):
        for path in tuple(self.devices):
            self.detach(path)
        self.mode = 'stopped'
        self.owner = None
        self.engine = Engine(self.emit)

    def scan(self):
        paths = set(list_devices())
        for path in tuple(self.failures):
            if path not in paths:
                self.failures.pop(path,None)
        for path in tuple(self.devices):
            if path not in paths:
                self.detach(path)
        for path in sorted(paths - self.devices.keys()):
            self.attach(path)

    def status(self):
        mode = self.mode
        if mode != 'stopped':
            mode = ('active' if self.engine.active else 'suspended') if self.devices else 'waiting'
        return {'ok':True,'state':mode,'keyboards':len(self.devices),'error':self.last_error if mode=='waiting' else ''}

    def command(self,cmd,uid):
        if cmd == 'status':
            return self.status()
        if cmd == 'heartbeat':
            if self.owner == uid:
                self.lease = time.monotonic()+12
            return self.status()
        if cmd not in ('start','resume','suspend','stop'):
            return {'ok':False,'error':'Perintah tidak valid.'}
        if not local_active(uid):
            return {'ok':False,'error':'Hanya sesi desktop lokal aktif yang boleh mengendalikan engine.'}
        if self.owner is not None and self.owner != uid and uid != 0:
            return {'ok':False,'error':'Engine dimiliki sesi pengguna lain.'}
        if cmd == 'stop':
            self.stop()
        elif cmd in ('start','resume'):
            if self.mode == 'stopped':
                self.owner = uid
                self.mode = 'running'
                self.next_scan = 0
                self.last_error = ''
            self.lease = time.monotonic()+12
            self.engine.set_active(True)
        elif cmd == 'suspend':
            if self.mode != 'stopped':
                self.engine.set_active(False)
        return self.status()

    def handle_client(self,listener):
        conn,_ = listener.accept()
        with conn:
            conn.settimeout(.25)
            try:
                _,uid,_ = struct.unpack('3i',conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
                # Each request is fixed, short and contains no keyboard data.
                buf = b''
                while b'\n' not in buf and len(buf)<64:
                    part = conn.recv(64-len(buf))
                    if not part: break
                    buf += part
                cmd = buf.decode('ascii').strip()
                result = self.command(cmd,uid)
                conn.sendall((json.dumps(result)+'\n').encode())
            except (OSError,UnicodeError):
                pass

    def loop(self):
        listener = socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        try: os.unlink(SOCKET)
        except FileNotFoundError: pass
        listener.bind(SOCKET)
        os.chmod(SOCKET,0o666)  # Peer UID authorization for all mutations.
        listener.listen(8)
        self.sel.register(listener,selectors.EVENT_READ,None)
        try:
            while self.running:
                now = time.monotonic()
                if self.mode != 'stopped' and now >= self.next_owner_check:
                    self.next_owner_check = now+3
                    if self.owner is None or now > self.lease or not local_active(self.owner):
                        self.stop()
                if self.mode != 'stopped' and now >= self.next_scan:
                    self.next_scan = now+1.5
                    self.scan()
                for key,_ in self.sel.select(.2):
                    path = key.data
                    if path is None:
                        self.handle_client(listener)
                        continue
                    if path not in self.devices:
                        continue
                    try:
                        events = list(self.devices[path][0].read())
                    except BlockingIOError:
                        continue
                    except OSError:
                        self.detach(path)
                        continue
                    try:
                        for event in events:
                            if event.type == e.EV_KEY:
                                self.engine.event(path,event.code,event.value)
                            elif not relay_non_key(self.devices[path][1],event):
                                self.stop()
                                break
                            if self.engine.emergency:
                                self.stop()
                                break
                    except OSError:
                        LOG.warning('Input forwarding failed; stopping all remapping')
                        self.stop()
        finally:
            self.stop()
            self.sel.close()
            listener.close()
            try: os.unlink(SOCKET)
            except FileNotFoundError: pass

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    s = Service()
    def shutdown(*_):
        s.running = False
    signal.signal(signal.SIGTERM,shutdown)
    signal.signal(signal.SIGINT,shutdown)
    s.loop()
