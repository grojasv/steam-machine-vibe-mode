"""Serves the TV screen with made-up data, to work on its look without a Steam Machine: python3 docs/fake.py on|off|bye|sched|time|empty [port]"""
import http.server, json, os, sys, time
phase = sys.argv[1]; port = int(sys.argv[2]) if len(sys.argv) > 2 else 47990
page = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../app/index.html')
names = 'arcade-cabinet bird-atlas cookbook dice-roller family-tree garden-planner map-maker pixel-pets radio space-golf tiny-blog weather-owl'.split()
t = time.time(); on = phase in ('on', 'sched')
state = {'phase': 'off' if phase in ('time', 'bye') else 'on' if phase == 'empty' else phase, 'until': t + 7200, 'grace': t + 1500 if phase == 'sched' else None,
         'projects': [] if phase == 'empty' else names, 'agents': {'bird-atlas': 'working', 'garden-planner': 'working', 'space-golf': 'working', 'radio': 'waiting'} if on else {},
         'unsaved': ['radio', 'cookbook', 'map-maker'] if phase == 'bye' else ['radio'] if on else [], 'health': {'used': 6, 'total': 15, 'temp': 54, 'free': 380}, 'steamSleeps': False}
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        api = self.path.startswith('/api'); body = json.dumps(state).encode() if api else open(page, 'rb').read()
        if phase == 'time' and not api: body = body.replace(b'st=null,view=null', b"st=null,view='time'")
        if phase == 'bye' and not api: body = body.replace(b'bye=null,down', b'bye=true,down')
        self.send_response(200); self.send_header('Content-Type', 'application/json' if api else 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
http.server.HTTPServer(('127.0.0.1', port), H).serve_forever()
