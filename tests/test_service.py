"""Control and attach tests using fake evdev devices; no real input access."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'package/usr/lib/dv0-mirror-qwerty'))
fake=types.ModuleType('evdev')
fake.InputDevice=Mock()
fake.UInput=Mock()
fake.list_devices=Mock(return_value=[])
fake.ecodes=types.SimpleNamespace(BUS_VIRTUAL=6,EV_KEY=1)
spec=importlib.util.spec_from_file_location('audit_daemon',Path(__file__).resolve().parents[1]/'package/usr/lib/dv0-mirror-qwerty/daemon.py')
daemon=importlib.util.module_from_spec(spec)
with patch.dict(sys.modules,{'evdev':fake}):
    spec.loader.exec_module(daemon)

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.s=daemon.Service()
        self.s.sel.close()
        self.s.sel=Mock()
        self.dev=Mock(name='physical_device')
        self.dev.name='Logitech wireless keyboard'
        self.dev.info=types.SimpleNamespace(bustype=3)
        self.dev.capabilities.return_value={1:[16,30,44,57,28],2:[8]}
        self.dev.active_keys.return_value=[]
        self.dev.input_props.return_value=[]
        self.dev.read.side_effect=BlockingIOError
        self.ui=Mock(name='virtual_device')
        self.device_patch=patch.object(daemon,'InputDevice',return_value=self.dev)
        self.ui_patch=patch.object(daemon,'UInput',return_value=self.ui)
        self.device_patch.start();self.ui_patch.start()
        self.addCleanup(self.device_patch.stop);self.addCleanup(self.ui_patch.stop)
    def test_begin_suspend_resume_stop(self):
        with patch.object(daemon,'local_active',return_value=True):
            self.assertEqual(self.s.command('start',1000)['state'],'waiting')
            self.s.attach('/dev/input/event5')
            self.assertEqual(self.s.status()['state'],'active')
            self.s.command('suspend',1000)
            self.assertEqual(self.s.status()['state'],'suspended')
            self.s.command('resume',1000)
            self.assertEqual(self.s.status()['state'],'active')
            self.s.command('stop',1000)
            self.assertEqual(self.s.status()['state'],'stopped')
            self.dev.ungrab.assert_called_once()
            self.ui.close.assert_called_once()
    def test_unauthorized_commands(self):
        with patch.object(daemon,'local_active',return_value=False):
            self.assertFalse(self.s.command('start',1001)['ok'])
            self.assertEqual(self.s.status()['state'],'stopped')
        with patch.object(daemon,'local_active',return_value=True):
            self.s.command('start',1000)
            self.assertFalse(self.s.command('stop',1001)['ok'])
    def test_heartbeat_owner_only(self):
        with patch.object(daemon,'local_active',return_value=True):
            self.s.command('start',1000)
            self.s.lease=1
            self.s.command('heartbeat',1001)
            self.assertEqual(self.s.lease,1)
            self.s.command('heartbeat',1000)
            self.assertGreater(self.s.lease,1)
    def test_other_virtual_device_not_grabbed(self):
        self.dev.info.bustype=6
        self.s.attach('/dev/input/event7')
        self.dev.grab.assert_not_called()
        self.dev.close.assert_called_once()
    def test_held_keyboard_not_grabbed(self):
        self.dev.active_keys.return_value=[42]
        self.s.attach('/dev/input/event5')
        self.dev.grab.assert_not_called()
        self.dev.close.assert_called_once()
    def test_handover_queued_events_drained_before_grab(self):
        self.dev.read.side_effect=None
        self.dev.read.return_value=[object()]
        self.s.attach('/dev/input/event5')
        self.dev.read.assert_called_once()
        self.dev.grab.assert_called_once()
        self.ui.write.assert_not_called()
    def test_grab_failure_closes_virtual_and_physical_devices(self):
        self.dev.grab.side_effect=OSError('already grabbed')
        self.s.attach('/dev/input/event5')
        self.assertEqual(len(self.s.devices),0)
        self.dev.close.assert_called_once()
        self.ui.close.assert_called_once()
    def test_detach_release_error_keeps_other_device_usable(self):
        self.s.attach('/dev/input/event5')
        self.s.engine.event('/dev/input/event5',42,1)
        self.ui.write.side_effect=OSError('unplugged')
        self.s.detach('/dev/input/event5')
        self.assertFalse(self.s.engine.routes)
        self.assertFalse(self.s.devices)
        self.ui.close.assert_called_once()

if __name__=='__main__': unittest.main()
