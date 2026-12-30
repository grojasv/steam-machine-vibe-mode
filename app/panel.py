#!/usr/bin/python3
"""Vibe Mode controller: serves the TV screen on 127.0.0.1 and starts/stops the agents' service."""
import glob, json, os, sqlite3, subprocess, sys, threading, time, urllib.request
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser('~')
ROOT = os.path.dirname(HERE)              # ~/vibe-mode, with app/, home/ and config.json
sys.path.insert(0, HERE)
import gamepad
from steam_shortcut import APPID
STATE = f'{ROOT}/state.json'
cfg = {'name': 'vibe-mode', 'port': 47800, 't3_port': 3773}
try: cfg.update(json.load(open(f'{ROOT}/config.json')))
except (OSError, ValueError): pass
NAME, PORT, T3_PORT = cfg['name'], cfg['port'], cfg['t3_port']
SERVICE, UBUNTU_HOME = f'{NAME}.service', cfg.get('home') or f'{ROOT}/home'
GRACE = 30 * 60            # a scheduled turn-off waits this long for working agents
lock = threading.RLock()
s = {'until': None, 'grace': None, 'failed': False}
agents = {'at': 0, 'projects': {}}   # project -> 'working' | 'waiting' | 'both'
projects = {}                         # title -> folder
unsaved = []
woke = {'slept': None, 'at': 0}     # when the machine last woke from sleep
try: s.update(json.load(open(STATE)))
except (OSError, ValueError): pass


def run(*cmd, timeout=30):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

def save():
    tmp = STATE + '.tmp'
    with open(tmp, 'w') as f: json.dump(s, f)
    os.replace(tmp, STATE)

def service():
    return run('systemctl', '--user', 'is-active', SERVICE).stdout.strip()

def t3_ready():
    try: urllib.request.urlopen(f'http://127.0.0.1:{T3_PORT}/', timeout=2); return True
    except OSError: return False

def until_for(choice):
    now = datetime.now()
    if choice == 'manual': return None
    if choice == '2h': return time.time() + 7200
    hour = {'23': 23, '8': 8}[choice]
    t = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    return (t if t > now else t + timedelta(days=1)).timestamp()

def turn_on(choice):
    until = until_for(choice)
    with lock:
        s.update(until=until, grace=None, failed=False); save()
        if service() not in ('active', 'activating'):
            agents.update(at=0, projects={})
            run('systemctl', '--user', 'reset-failed', SERVICE)
            r = run('systemctl', '--user', 'start', SERVICE)
            s['failed'] = r.returncode != 0; save()

def turn_off():
    with lock:
        s.update(until=None, grace=None, failed=False); save()
        run('systemctl', '--user', 'stop', SERVICE, timeout=60)
        run('systemctl', '--user', 'reset-failed', SERVICE)   # stopping the container always looks like a failure
        agents.update(at=0, projects={})

def close_screen():
    # Chrome ignores a polite SIGTERM here, and this window has nothing to save. Asking first only made leaving 3 seconds slower.
    run('pkill', '-KILL', '-f', f'user-data-dir=.*/{NAME}-screen')

def read_projects():
    """{title: folder} of the projects in T3 Code, the one you wrote to last first: the screen may not have room for all.
    T3 has no command that lists them, so this reads its database."""
    alive = 'p.deleted_at is null and p.archived_at is null'
    recent = f"""select p.title, p.workspace_root from projection_projects p left join projection_threads t on t.project_id = p.project_id
                 where {alive} group by p.project_id order by max(p.created_at, coalesce(max(t.latest_user_message_at), '')) desc"""
    try:
        db = sqlite3.connect(f'file:{UBUNTU_HOME}/.t3/userdata/statev2.sqlite?mode=ro', uri=True, timeout=5)
        try:
            try: rows = db.execute(recent).fetchall()
            except sqlite3.Error: rows = db.execute(f'select title, workspace_root from projection_projects p where {alive} order by title').fetchall()
        finally: db.close()
        out = {}
        for title, folder in rows: out.setdefault(title, folder)
        return out
    except sqlite3.Error:      # not there yet, or T3 changed it: show the git folders in ~/projects instead
        return {os.path.basename(d): d for d in sorted((os.path.dirname(p) for p in glob.glob(f'{UBUNTU_HOME}/projects/*/.git')), key=os.path.getmtime, reverse=True)}

def poll_agents():
    if not projects: return agents.update(at=time.time(), projects={})
    names = {d: n for n, d in projects.items()}
    r = run('podman', '--events-backend=none', 'exec', '-u', str(os.getuid()), '-e', f'HOME={UBUNTU_HOME}', NAME, 'bash', f'{HERE}/agent-status.sh', *names, timeout=60)
    out = {}
    for line in r.stdout.splitlines():
        folder, _, state = line.partition('\t')
        if state and folder in names: out[names[folder]] = state
    if r.returncode == 0: agents.update(at=time.time(), projects=out)

def poll_unsaved():
    found = []
    for name, d in list(projects.items()):
        if not os.path.exists(f'{d}/.git'): continue
        trees = [l[9:] for l in run('git', '-C', d, 'worktree', 'list', '--porcelain').stdout.splitlines() if l.startswith('worktree ')]
        dirty = any(run('git', '-C', t, 'status', '--porcelain').stdout.strip() for t in trees if os.path.isdir(t))
        if dirty or run('git', '-C', d, 'log', '--branches', '--not', '--remotes', '--oneline', '-1').stdout.strip():
            found.append(name)
    unsaved[:] = found

def poll_projects():
    new = read_projects()
    projects.clear(); projects.update(new)

def note_wake():
    slept = time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic()   # total time spent asleep since boot
    if woke['slept'] is not None and slept - woke['slept'] > 5: woke['at'] = time.time()
    woke['slept'] = slept

def game_running():
    out = run('pgrep', '-af', 'SteamLaunch AppId=').stdout.splitlines()
    return any(f'{NAME}/app/open.sh' not in l for l in out)

def sleep_machine():
    """After a scheduled turn-off only. Never during a game, or just after someone woke the machine."""
    note_wake()
    why = ('a game is open' if game_running() else 'it just woke up' if time.time() - woke['at'] < GRACE
           else 'the agents are on' if service() in ('active', 'activating') else None)
    print('sleep:', f'skipped, {why}' if why else 'now', flush=True)
    if not why:
        r = run('systemctl', 'suspend')
        if r.returncode: print('sleep failed:', r.stderr.strip(), flush=True)

def loop():
    n = 0
    while True:
        try:
            note_wake()
            poll_projects()
            on = service() == 'active'
            if on and t3_ready(): poll_agents()
            if n % 6 == 0: poll_unsaved()
            now = time.time()
            with lock:
                if on and s['until'] and now >= s['until']:
                    if not s['grace']: s['grace'] = s['until'] + GRACE; save()
                    fresh = now - agents['at'] < 60
                    working = bool({'working', 'both'} & set(agents['projects'].values()))
                    if now >= s['grace'] or (fresh and not working): turn_off(); sleep_machine()
        except Exception as e: print('loop:', repr(e), flush=True)
        n += 1; time.sleep(10)

def health():
    m = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/meminfo')}
    temps = []
    for f in glob.glob('/sys/class/hwmon/hwmon*/temp1_input'):
        try:
            if open(os.path.dirname(f) + '/name').read().strip() in ('k10temp', 'amdgpu'): temps.append(int(open(f).read()) / 1000)
        except OSError: pass
    d = os.statvfs(HOME)
    return {'used': round((m['MemTotal'] - m['MemAvailable']) / 1048576), 'total': round(m['MemTotal'] / 1048576),
            'temp': round(max(temps)) if temps else None, 'free': round(d.f_bavail * d.f_frsize / 1e9)}

def steam_sleeps():
    """True if Steam's own timer would put the machine to sleep."""
    try:
        for l in open(f'{HOME}/.local/share/Steam/config/config.vdf', errors='ignore'):
            if '"IdleSuspendACSeconds"' in l: return l.split('"')[3] != '0'
    except (OSError, IndexError): return None
    return True

def snapshot():
    a = service()
    phase = 'off'
    # T3's "No project" (chats without one) only gets a window while somebody is there
    shown = [n for n, d in list(projects.items()) if not d.rstrip('/').endswith('/.t3/scratch') or n in agents['projects']]
    if a in ('active', 'activating'): phase = 'starting' if not t3_ready() else ('sched' if s['grace'] else 'on')
    elif s['failed'] or a == 'failed': phase = 'failed'
    return {'phase': phase, 'until': s['until'], 'grace': s['grace'], 'projects': shown,
            'agents': agents['projects'] if phase in ('on', 'sched') else {}, 'unsaved': unsaved,
            'health': health(), 'steamSleeps': steam_sleeps()}

def listening():
    """Buttons only count while Vibe Mode is the app on the TV, never during a game."""
    front = gamepad.in_front(APPID)
    return front if front is not None else not game_running()

class H(BaseHTTPRequestHandler):
    def pad(self):
        """A stream with the controller's buttons, for as long as the screen is open."""
        self.send_response(200); self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-store'); self.end_headers()
        pads = gamepad.Pads(); off = {'a': 0, 'b': 0, 'u': 0, 'd': 0}; sent = off
        try:
            while True:
                for now in pads.changes(1):
                    if now != sent and any(now.values()) and not any(sent.values()) and not listening(): continue
                    if now == sent: continue
                    sent = now; self.wfile.write(f'data: {json.dumps(now)}\n\n'.encode())
                pads.scan()
                if any(sent.values()) and not listening(): sent = off; self.wfile.write(f'data: {json.dumps(off)}\n\n'.encode())
                self.wfile.write(b':\n\n')      # fails once the screen is closed
        except OSError: pass
        finally: pads.close()
    def reply(self, code, body, kind='application/json'):
        try:
            self.send_response(code); self.send_header('Content-Type', kind)
            self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError): pass   # the screen was closed
    def local(self):  # stops other web pages from reaching the controls
        ok = self.headers.get('Host') in (f'127.0.0.1:{PORT}',) and self.headers.get('Origin') in (None, f'http://127.0.0.1:{PORT}')
        if not ok: self.reply(403, b'{}')
        return ok
    def do_GET(self):
        if not self.local(): return
        if self.path == '/api/state': return self.reply(200, json.dumps(snapshot()).encode())
        if self.path == '/api/pad': return self.pad()
        if self.path in ('/', '/index.html'): return self.reply(200, open(f'{HERE}/index.html', 'rb').read(), 'text/html; charset=utf-8')
        self.reply(404, b'{}')
    def do_POST(self):
        if not self.local(): return
        if self.headers.get('X-Vibe') != '1': return self.reply(403, b'{}')
        try:
            if self.path == '/api/off': turn_off()
            elif self.path.startswith('/api/on/') and self.path[8:] in ('manual', '2h', '23', '8'): turn_on(self.path[8:])
            elif self.path == '/api/quit': threading.Thread(target=close_screen).start()
            else: return self.reply(404, b'{}')
            self.reply(200, json.dumps(snapshot()).encode())
        except Exception as e:
            print('post:', repr(e), flush=True); self.reply(500, b'{}')
    def log_message(self, *a): pass

if __name__ == '__main__':
    threading.Thread(target=loop, daemon=True).start()
    ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
