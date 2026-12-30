"""Reads game controllers directly from Linux. Chrome, inside its sandbox, does not find Steam's controller."""
import fcntl, glob, os, re, select, struct, subprocess, time
EVENT = struct.Struct('llHHi')
SOUTH, EAST, UP, DOWN = 0x130, 0x131, 0x220, 0x221      # A, B and the D-pad of some controllers
STICK_Y, HAT_Y = 1, 17

def is_gamepad(event):
    """True if the device has an A button. Mice and keyboards don't, so they are never opened."""
    try: words = open(f'/sys/class/input/{event}/device/capabilities/key').read().split()
    except OSError: return False
    word, bit = divmod(SOUTH, 64)
    return len(words) > word and bool(int(words[-1 - word], 16) >> bit & 1)

def in_front(app_id):
    """Is this app the one on the TV? None if we can't tell, for example in Desktop Mode."""
    try: out = subprocess.run(['xprop', '-display', ':0', '-root', 'GAMESCOPE_FOCUSED_APP'], capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.TimeoutExpired): return None
    m = re.search(r'= (\d+)', out)
    return int(m[1]) == app_id if m else None

class Pads:
    def __init__(self): self.open = {}; self.scan()
    def scan(self):
        found = {os.path.basename(p) for p in glob.glob('/dev/input/event*')}
        for e in set(self.open) - found: self.drop(e)
        for e in sorted(found - set(self.open)):
            if not is_gamepad(e): continue
            try: fd = os.open(f'/dev/input/{e}', os.O_RDONLY | os.O_NONBLOCK)
            except OSError: continue
            try: top = struct.unpack('6i', fcntl.ioctl(fd, 0x80184540 + STICK_Y, bytes(24)))[2]
            except OSError: top = 32767
            self.open[e] = {'fd': fd, 'top': top or 1, 'a': 0, 'b': 0, 'hat': 0, 'stick': 0}
    def drop(self, e): os.close(self.open.pop(e)['fd'])
    def close(self):
        for e in list(self.open): self.drop(e)
    def state(self):
        d = self.open.values(); y = [v for p in d for v in (p['hat'], p['stick'])]
        return {'a': int(any(p['a'] for p in d)), 'b': int(any(p['b'] for p in d)), 'u': int(-1 in y), 'd': int(1 in y)}
    def changes(self, wait):
        """Yields every state seen in up to `wait` seconds, so a quick press is never lost."""
        fds = {p['fd']: e for e, p in self.open.items()}
        if not fds: time.sleep(wait); return
        for fd in select.select(list(fds), [], [], wait)[0]:
            p = self.open[fds[fd]]
            try: data = os.read(fd, EVENT.size * 64)
            except BlockingIOError: continue
            except OSError: self.drop(fds[fd]); yield self.state(); continue      # unplugged
            before = self.state()
            for _, _, kind, code, value in EVENT.iter_unpack(data):
                if kind == 1 and code in (SOUTH, EAST): p['a' if code == SOUTH else 'b'] = int(value > 0)
                elif kind == 1 and code in (UP, DOWN): p['hat'] = (-1 if code == UP else 1) if value else 0
                elif kind == 3 and code == HAT_Y: p['hat'] = value
                elif kind == 3 and code == STICK_Y: p['stick'] = 0 if abs(value) < p['top'] * .6 else 1 if value > 0 else -1
                now = self.state()
                if now != before: before = now; yield now
