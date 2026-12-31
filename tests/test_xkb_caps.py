"""Optional integration test with a real XKB keymap, no display or input grab."""
import ctypes as c
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'package/usr/lib/dv0-mirror-qwerty'))
from engine import Engine, LEFT_SHIFT, CAPS

class XkbTest(unittest.TestCase):
    def test_caps_lock_state_on_and_off(self):
        try:
            lib=c.CDLL('libxkbcommon.so.0')
        except OSError:
            self.skipTest('libxkbcommon not available')
        p=c.c_void_p
        class Names(c.Structure):
            _fields_=[(v,c.c_char_p) for v in ('rules','model','layout','variant','options')]
        def func(name,restype,*args):
            f=getattr(lib,name)
            f.restype=restype
            f.argtypes=list(args)
            return f
        ctx_new=func('xkb_context_new',p,c.c_int)
        km_new=func('xkb_keymap_new_from_names',p,p,c.POINTER(Names),c.c_int)
        state_new=func('xkb_state_new',p,p)
        update=func('xkb_state_update_key',c.c_int,p,c.c_uint,c.c_int)
        get_utf8=func('xkb_state_key_get_utf8',c.c_int,p,c.c_uint,c.c_char_p,c.c_size_t)
        ctx=ctx_new(0)
        self.assertTrue(ctx)
        self.addCleanup(func('xkb_context_unref',None,p),ctx)
        names=Names(b'evdev',b'pc105',b'us',b'',b'')
        km=km_new(ctx,c.byref(names),0)
        if not km:
            self.skipTest('Default US XKB keymap not available')
        self.addCleanup(func('xkb_keymap_unref',None,p),km)
        state=state_new(km)
        self.assertTrue(state)
        self.addCleanup(func('xkb_state_unref',None,p),state)
        engine=Engine(lambda d,k,v:update(state,k+8,1 if v else 0))
        def char():
            b=c.create_string_buffer(16)
            get_utf8(state,16+8,b,16)
            return b.value.decode()
        def toggle():
            for k,v in [(LEFT_SHIFT,1),(CAPS,1),(CAPS,0),(LEFT_SHIFT,0)]:
                engine.event('a',k,v)
        self.assertEqual(char(),'q')
        toggle()
        self.assertEqual(char(),'Q')
        toggle()
        self.assertEqual(char(),'q')
if __name__=='__main__': unittest.main()
