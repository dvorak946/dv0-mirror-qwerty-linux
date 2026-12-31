import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'package/usr/lib/dv0-mirror-qwerty'))
from engine import *
class Tests(unittest.TestCase):
    def setUp(self):
        self.out=[]
        self.e=Engine(lambda d,c,v:self.out.append((d,c,v)))
    def event(self,c,v,d='a'):
        self.e.event(d,c,v)
    def tap(self,c,d='a'):
        self.event(c,1,d);self.event(c,0,d)
    def test_normal(self):
        self.tap(16)
        self.assertEqual(self.out,[('a',16,1),('a',16,0)])
    def test_space(self):
        self.event(SPACE,1)
        self.assertEqual(self.out,[])
        self.event(SPACE,0)
        self.assertEqual(self.out,[('a',SPACE,1),('a',SPACE,0)])
    def test_all_mirror_pairs(self):
        self.assertEqual(len(MIRROR),40)
        for src,dst in MIRROR.items():
            self.out.clear()
            self.event(SPACE,1);self.tap(src);self.event(SPACE,0)
            self.assertEqual(self.out,[('a',dst,1),('a',dst,0)])
    def test_hold_multiple(self):
        self.event(SPACE,1);self.tap(16);self.tap(17);self.event(SPACE,0)
        self.assertEqual(self.out,[('a',25,1),('a',25,0),('a',24,1),('a',24,0)])
    def test_caps(self):
        self.tap(CAPS);self.event(SPACE,1);self.tap(CAPS);self.event(SPACE,0)
        self.assertEqual(self.out,[('a',BACKSPACE,1),('a',BACKSPACE,0),('a',ENTER,1),('a',ENTER,0)])
    def test_left_shift_caps_lock(self):
        self.event(LEFT_SHIFT,1)
        self.tap(CAPS)
        self.tap(CAPS)
        self.event(LEFT_SHIFT,0)
        self.assertEqual(self.out,[('a',LEFT_SHIFT,1),('a',CAPS,1),('a',CAPS,0),
                                   ('a',CAPS,1),('a',CAPS,0),('a',LEFT_SHIFT,0)])
    def test_left_shift_caps_ignores_repeat(self):
        self.event(LEFT_SHIFT,1)
        self.event(CAPS,1)
        self.event(CAPS,2)
        self.event(CAPS,2)
        self.event(LEFT_SHIFT,0)
        self.event(CAPS,0)
        self.assertEqual(self.out,[('a',LEFT_SHIFT,1),('a',CAPS,1),('a',CAPS,0),('a',LEFT_SHIFT,0)])
    def test_left_shift_caps_across_devices(self):
        self.event(LEFT_SHIFT,1,'a');self.tap(CAPS,'b');self.event(LEFT_SHIFT,0,'a')
        self.assertEqual(self.out,[('a',LEFT_SHIFT,1),('b',CAPS,1),('b',CAPS,0),('a',LEFT_SHIFT,0)])
    def test_space_caps_precedes_shift_caps(self):
        self.event(LEFT_SHIFT,1);self.event(SPACE,1);self.tap(CAPS);self.event(SPACE,0);self.event(LEFT_SHIFT,0)
        self.assertEqual(self.out,[('a',LEFT_SHIFT,1),('a',LEFT_SHIFT,0),('a',ENTER,1),('a',ENTER,0),('a',LEFT_SHIFT,1),('a',LEFT_SHIFT,0)])
    def test_right_shift_caps_toggle(self):
        self.event(54,1);self.tap(CAPS);self.event(54,0)
        self.assertEqual(self.out,[('a',54,1),('a',CAPS,1),('a',CAPS,0),('a',54,0)])
    def test_modifier(self):
        self.event(42,1);self.event(SPACE,1);self.tap(16);self.event(SPACE,0);self.event(42,0)
        self.assertEqual(self.out,[('a',42,1),('a',25,1),('a',25,0),('a',42,0)])
    def test_control_toggle_and_space(self):
        self.event(29,1);self.tap(SPACE);self.event(29,0)
        self.assertFalse(self.e.active)
        self.out.clear()
        self.event(SPACE,1);self.tap(16);self.event(SPACE,0);self.tap(CAPS)
        self.assertEqual(self.out,[('a',SPACE,1),('a',16,1),('a',16,0),('a',SPACE,0),('a',CAPS,1),('a',CAPS,0)])
        self.event(97,1);self.tap(SPACE);self.event(97,0)
        self.assertTrue(self.e.active)
    def test_repeat(self):
        self.event(SPACE,1);self.event(16,1);self.event(16,2);self.event(16,0);self.event(SPACE,0)
        self.assertEqual(self.out,[('a',25,1),('a',25,0)]*2)
    def test_normal_repeat(self):
        self.event(16,1);self.event(16,2);self.event(16,0)
        self.assertEqual(self.out,[('a',16,1),('a',16,2),('a',16,0)])
    def test_suspend_pending_space(self):
        self.event(SPACE,1);self.e.set_active(False);self.event(SPACE,0)
        self.assertEqual(self.out,[])
    def test_release_order(self):
        self.event(SPACE,1);self.event(16,1);self.event(SPACE,0);self.event(16,0)
        self.assertEqual(self.out,[('a',25,1),('a',25,0)])
    def test_cross_device(self):
        self.event(SPACE,1,'a');self.tap(16,'b');self.event(SPACE,0,'a')
        self.assertEqual(self.out,[('b',25,1),('b',25,0)])
    def test_disconnect_releases(self):
        self.event(42,1);self.event(16,1);self.e.detach('a')
        self.assertEqual(set(self.out[-2:]),{('a',42,0),('a',16,0)})
        self.assertFalse(self.e.routes)
    def test_emergency(self):
        self.event(42,1);self.event(54,1);self.tap(ESC)
        self.assertTrue(self.e.emergency)
        self.assertNotIn(('a',ESC,1),self.out)
    def test_nonmapped(self):
        self.event(SPACE,1);self.tap(15);self.event(SPACE,0)
        self.assertEqual(self.out,[('a',15,1),('a',15,0),('a',SPACE,1),('a',SPACE,0)])
if __name__=='__main__': unittest.main(verbosity=2)
