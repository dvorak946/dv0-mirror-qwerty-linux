import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as Event
from collections import namedtuple
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'package/usr/lib/dv0-mirror-qwerty'))
from device_policy import *

AbsInfo = namedtuple('AbsInfo','value min max fuzz flat resolution')
class FakeUI:
    def __init__(self): self.output=[]
    def write(self,t,c,v): self.output.append((t,c,v))
    def syn(self): self.output.append((0,0,0))

class DeviceTests(unittest.TestCase):
    def test_internal_keyboard(self):
        caps={0:[],1:[16,30,44,57,28],4:[4],17:[0]}
        self.assertEqual(set(virtual_capabilities('AT Translated Set 2 keyboard',caps)),{EV_KEY})
    def test_logitech_hybrid(self):
        axes=[(32,AbsInfo(0,-1,1,0,0,0))]
        caps={0:[],1:[16,30,44,57,28,272],2:[6,8],3:axes,4:[4],17:[0]}
        v=virtual_capabilities('Logitech Wireless Keyboard PID:4023',caps)
        self.assertEqual(v[EV_REL],[6,8])
        self.assertEqual(v[EV_ABS],axes)
        self.assertIn(272,v[EV_KEY])
        self.assertIn(25,v[EV_KEY])
        self.assertNotIn(17,v)
        self.assertEqual(axes,caps[EV_ABS])
    def test_bluetooth_keyboard(self):
        self.assertIsNotNone(virtual_capabilities('Bluetooth Keyboard',{1:[16,30,44,57,28]}))
    def test_mouse_excluded(self):
        self.assertIsNone(virtual_capabilities('Logitech Wireless Mouse',{1:[272,273,274],2:[0,1,8],3:[]}))
    def test_touchpad_excluded(self):
        self.assertIsNone(virtual_capabilities('FocalTechPS/2 FocalTech Touchpad',{1:[272,330],3:[(0,AbsInfo(0,0,100,0,0,0))]}))
    def test_virtual_excluded(self):
        self.assertIsNone(virtual_capabilities(PREFIX,{1:[16,30,44,57,28],2:[8]}))
    def test_hotkeys_excluded(self):
        self.assertIsNone(virtual_capabilities('Asus WMI hotkeys',{1:[113,114,115]}))
    def test_switch_forwarded(self):
        ui=FakeUI()
        self.assertTrue(relay_non_key(ui,Event(type=EV_SW,code=0,value=1)))
        self.assertEqual(ui.output,[(EV_SW,0,1)])
    def test_relative_absolute_sync(self):
        ui=FakeUI()
        for t,c,v in [(EV_REL,8,-1),(EV_ABS,32,1),(EV_SYN,SYN_REPORT,0)]:
            self.assertTrue(relay_non_key(ui,Event(type=t,code=c,value=v)))
        self.assertEqual(ui.output,[(EV_REL,8,-1),(EV_ABS,32,1),(0,0,0)])
    def test_syn_dropped(self):
        ui=FakeUI()
        self.assertFalse(relay_non_key(ui,Event(type=EV_SYN,code=SYN_DROPPED,value=0)))
        self.assertEqual(ui.output,[])
    def test_scan_code_ignored(self):
        ui=FakeUI()
        self.assertTrue(relay_non_key(ui,Event(type=4,code=4,value=123)))
        self.assertEqual(ui.output,[])

if __name__=='__main__': unittest.main()
