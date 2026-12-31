"""Regression audit of AHK parity, mode transitions and failure handling."""
import itertools
import random
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'package/usr/lib/dv0-mirror-qwerty'))
from engine import *

# Independent expected layout from MIRROR-QWERTY.AHK, not derived from MIRROR.
ROWS = [(list(range(2,12)), '1234567890', '0987654321'),
        (list(range(16,26)), 'qwertyuiop', 'poiuytrewq'),
        (list(range(30,40)), 'asdfghjkl;', ';lkjhgfdsa'),
        (list(range(44,54)), 'zxcvbnm,./', '/.,mnbvcxz')]
KEYS = {char:code for row, chars, _ in ROWS for code,char in zip(row,chars)}
EXPECTED = {code:KEYS[dest] for row,_,targets in ROWS for code,dest in zip(row,targets)}

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.out=[]
        self.engine=Engine(lambda d,c,v:self.out.append((d,c,v)))
    def event(self,k,v,d='a'):
        self.engine.event(d,k,v)
    def tap(self,k,d='a'):
        self.event(k,1,d);self.event(k,0,d)
    def test_ahk_map_independent(self):
        self.assertEqual(EXPECTED,MIRROR)
    def test_every_mapping_with_every_modifier_subset(self):
        # Ctrl must be pressed *after* Space, or Ctrl+Space intentionally
        # invokes Suspend. Test all 256 subsets of the 8 physical modifiers.
        modifiers=sorted(MODIFIERS)
        cases=0
        for mask in range(1<<len(modifiers)):
            held=[k for i,k in enumerate(modifiers) if mask & (1<<i)]
            for src,dst in EXPECTED.items():
                self.out.clear()
                self.event(SPACE,1)
                for mod in held: self.event(mod,1)
                self.tap(src)
                for mod in reversed(held): self.event(mod,0)
                self.event(SPACE,0)
                expected=[('a',m,1) for m in held]+[('a',dst,1),('a',dst,0)]+[('a',m,0) for m in reversed(held)]
                self.assertEqual(self.out,expected,(mask,src,dst))
                self.assertFalse(self.engine.routes)
                self.assertFalse(self.engine.spaces)
                cases+=1
        self.assertEqual(cases,10240)
    def test_caps_other_modifiers_native(self):
        for mod in sorted(CTRL|ALT|SUPER):
            self.out.clear()
            self.event(mod,1);self.tap(CAPS);self.event(mod,0)
            self.assertEqual(self.out,[('a',mod,1),('a',CAPS,1),('a',CAPS,0),('a',mod,0)])
    def test_enter_unmodified_with_modifiers_held(self):
        self.event(SPACE,1)
        self.event(29,1,'b')
        self.event(42,1)
        self.event(56,1)
        self.out.clear()
        self.tap(CAPS)
        expected=[('a',42,0),('a',56,0),('b',29,0),
                  ('a',ENTER,1),('a',ENTER,0),('a',42,1),('a',56,1),('b',29,1)]
        # Different devices may be visited in creation order. Verify exact
        # key state around Enter, rather than requiring a specific device order.
        start=self.out.index(('a',ENTER,1))
        end=self.out.index(('a',ENTER,0))
        self.assertCountEqual(self.out[:start],expected[:3])
        self.assertEqual(self.out[start:end+1],expected[3:5])
        self.assertCountEqual(self.out[end+1:],expected[5:])
        self.out.clear()
        self.event(56,0);self.event(42,0);self.event(29,0,'b');self.event(SPACE,0)
        self.assertEqual(self.out,[('a',56,0),('a',42,0),('b',29,0)])
    def test_suspend_repeat_mid_chord(self):
        self.event(SPACE,1);self.event(16,1)
        self.engine.set_active(False)
        self.out.clear()
        self.event(16,2);self.event(16,0);self.event(SPACE,0)
        self.assertEqual(self.out,[])
        self.tap(16);self.assertEqual(self.out,[('a',16,1),('a',16,0)])
    def test_resume_old_space_never_reactivates_layer(self):
        self.event(SPACE,1)
        self.engine.set_active(False);self.engine.set_active(True)
        self.out.clear()
        self.tap(16);self.event(SPACE,0)
        self.assertEqual(self.out,[('a',16,1),('a',16,0)])
        self.out.clear()
        self.event(SPACE,1);self.tap(16);self.event(SPACE,0)
        self.assertEqual(self.out,[('a',25,1),('a',25,0)])
    def test_ctrl_toggle_during_held_space_on_other_keyboard(self):
        self.event(SPACE,1)
        self.event(29,1,'b');self.tap(SPACE,'b');self.tap(SPACE,'b');self.event(29,0,'b')
        self.assertTrue(self.engine.active)
        self.out.clear()
        self.tap(16);self.event(SPACE,0)
        self.assertEqual(self.out,[('a',16,1),('a',16,0)])
    def test_repeat_caps_cancelled_on_suspend(self):
        self.event(CAPS,1)
        self.engine.set_active(False)
        self.out.clear()
        self.event(CAPS,2);self.event(CAPS,0)
        self.assertEqual(self.out,[])
    def test_detach_error_clears_modifier_and_space(self):
        self.event(42,1,'b');self.event(SPACE,1,'b')
        self.event(29,1,'b')
        attempts=[]
        def failed(d,k,v):
            attempts.append((d,k,v))
            raise OSError('device removed')
        self.engine.emit=failed
        with self.assertRaises(OSError): self.engine.detach('b')
        self.assertCountEqual(attempts,[('b',29,0),('b',42,0)])
        self.assertFalse(self.engine.routes)
        self.assertFalse(self.engine.spaces)
        self.engine.emit=lambda d,k,v:self.out.append((d,k,v))
        self.out.clear()
        self.tap(16)
        self.assertEqual(self.out,[('a',16,1),('a',16,0)])
    def test_mapped_target_held_on_other_keyboard(self):
        self.event(25,1,'b')
        self.event(SPACE,1);self.tap(16);self.event(SPACE,0)
        self.event(25,0,'b')
        self.assertEqual(self.out,[('b',25,1),('b',25,2),('b',25,0)])
    def test_randomized_output_invariants(self):
        # Deterministic stress: press/release/repeat, mode switches, detach.
        codes=sorted(set(EXPECTED)|MODIFIERS|{SPACE,CAPS,ENTER,BACKSPACE,15,105})
        for seed in range(100):
            rng=random.Random(seed)
            physical=set()
            output=set()
            def emit(d,k,v):
                pair=(d,k)
                if v==1:
                    self.assertNotIn(pair,output);output.add(pair)
                elif v==0:
                    self.assertIn(pair,output);output.remove(pair)
                elif v==2:
                    self.assertIn(pair,output)
            e=Engine(emit)
            for _ in range(200):
                d=rng.choice(('a','b'));k=rng.choice(codes)
                action=rng.randrange(12)
                if action==0:
                    e.set_active(not e.active)
                elif action==1:
                    e.detach(d);physical={x for x in physical if x[0]!=d}
                elif (d,k) in physical:
                    v=rng.choice((0,2));e.event(d,k,v)
                    if v==0:physical.remove((d,k))
                else:
                    physical.add((d,k));e.event(d,k,1)
            e.detach('a');e.detach('b')
            self.assertFalse(output);self.assertFalse(e.routes);self.assertFalse(e.spaces)

if __name__=='__main__': unittest.main()
