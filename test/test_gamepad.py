"""Reading a controller, with made-up button presses. Linux: python3 test/test_gamepad.py"""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../app')); import gamepad as G
G.Pads.scan = lambda self: None
r, w = os.pipe(); os.set_blocking(r, False); p = G.Pads()
p.open['x'] = {'fd': r, 'top': 32767, 'a': 0, 'b': 0, 'hat': 0, 'stick': 0}
def play(*events):
    os.write(w, b''.join(G.EVENT.pack(0, 0, *e) for e in events))
    return [''.join(k for k in 'abud' if s[k]) for s in p.changes(1)]
assert play((1, G.SOUTH, 1), (0, 0, 0), (1, G.SOUTH, 0)) == ['a', ''], 'a quick press must not be lost'
assert play((1, G.SOUTH, 1)) == ['a'] and play((1, G.SOUTH, 2)) == [] and play((1, G.SOUTH, 0)) == ['']
assert play((3, G.HAT_Y, -1), (3, G.HAT_Y, 0)) == ['u', '']
assert play((3, G.STICK_Y, 9000), (3, G.STICK_Y, 30000), (3, G.STICK_Y, 0)) == ['d', '']
assert play((1, G.EAST, 1)) == ['b']; os.close(w)
print('PASS buttons, D-pad and stick')
