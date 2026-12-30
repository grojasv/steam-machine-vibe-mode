"""The TV screen with made-up data, to work on its look without a Steam Machine.
python3 docs/fake.py on|off|bye|sched|time|empty|many|failed [port], then open http://127.0.0.1:47990
Arrows move, Enter is A (hold it to turn off), Escape is B. Turning on and off works and takes a few seconds, like the real one."""
import http.server, json, os, sys, time
phase = sys.argv[1]; port = int(sys.argv[2]) if len(sys.argv) > 2 else 47990
page = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../app/index.html')
names = 'arcade-cabinet bird-atlas cookbook dice-roller family-tree garden-planner map-maker pixel-pets radio space-golf tiny-blog weather-owl'.split()
if phase == 'many': names += 'a-project-with-a-rather-long-name chess-club night-bus-times photo-frame recipe-scanner treasure-hunt'.split()
t = time.time()
busy = {'bird-atlas': 'working', 'garden-planner': 'working', 'space-golf': 'both' if phase == 'many' else 'working', 'radio': 'waiting'}
state = {'phase': {'time': 'off', 'bye': 'off', 'empty': 'on', 'many': 'on'}.get(phase, phase), 'until': t + 7200, 'grace': t + 1500 if phase == 'sched' else None,
         'projects': [] if phase == 'empty' else names, 'agents': busy if phase in ('on', 'sched', 'many') else {},
         'unsaved': ['radio', 'cookbook', 'map-maker'] if phase == 'bye' else ['radio'] if phase in ('on', 'sched', 'many') else [],
         'health': {'used': 6, 'total': 15, 'temp': 54, 'free': 380}, 'steamSleeps': False}
class H(http.server.BaseHTTPRequestHandler):
    def reply(self, body, kind='application/json'):
        self.send_response(200); self.send_header('Content-Type', kind); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path == '/api/pad':     # the real one streams the controller; here you have the keyboard
            self.reply(b'data: {}\n\n', 'text/event-stream')
            try:
                while True: time.sleep(5); self.wfile.write(b': still here\n\n')
            except OSError: return
        if self.path == '/api/state': return self.reply(json.dumps(state).encode())
        body = open(page, 'rb').read()
        if phase == 'time': body = body.replace(b'st=null,view=null', b"st=null,view='time'")
        if phase == 'bye': body = body.replace(b'bye=null,down', b'bye=true,down')
        self.reply(body, 'text/html; charset=utf-8')
    def do_POST(self):
        if self.path.startswith('/api/on/'):
            time.sleep(3); hours = {'manual': 0, '2h': 2}.get(self.path[8:], 6)
            state.update(phase='on', until=time.time() + hours * 3600 if hours else None, grace=None, agents=busy if names and state['projects'] else {})
        elif self.path == '/api/off': time.sleep(3); state.update(phase='off', until=None, grace=None, agents={})
        self.reply(json.dumps(state).encode())      # /api/quit does nothing here, so the goodbye goes away after 6 seconds
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
