"""When does it stop the agents and sleep? Every command is faked, so nothing really stops or sleeps. Linux: python3 test/test_panel.py"""
import os, sys, time, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../app')); sys.dont_write_bytecode = True; import panel as P
failed = []
P.poll_projects = lambda: None
P.save = lambda: None; P.t3_ready = lambda: False; P.poll_unsaved = lambda: None
real = P.run
def case(name, want, procs='', wokeago=None, state='on', manual=False, agents={}, over=10):
    calls = []; on = {'v': True}
    def fake(*c, timeout=0):
        calls.append(c); out = ''; rc = 0
        if 'is-active' in c: out = 'active' if on['v'] else 'inactive'
        if 'stop' in c: on['v'] = state == 'stuck'
        if c[0] == 'pgrep': out = procs
        return types.SimpleNamespace(stdout=out, returncode=rc, stderr='')
    P.run = fake
    P.woke.update(slept=None, at=time.time() - wokeago if wokeago else 0)
    P.s.update(until=time.time() - over, grace=None); P.agents.update(at=time.time(), projects=agents)
    if manual: P.turn_off()
    else:
        def stop(_): raise SystemExit
        P.time = types.SimpleNamespace(**{k: getattr(time, k) for k in ('time','monotonic','clock_gettime','CLOCK_BOOTTIME')}, sleep=stop)
        try: P.loop()
        except SystemExit: pass
        P.time = time
    slept = ('systemctl', 'suspend') in calls
    if slept != want: failed.append(name)
    print('PASS' if slept == want else 'FAIL', name, '-> sleeps' if slept else '-> stays awake')
vibe = '1 reaper SteamLaunch AppId=4107093032 -- "/home/deck/vibe-mode/app/open.sh"'
case('time reached, no agents', True)
case('only the Vibe Mode screen open', True, vibe)
case('game open', False, vibe + '\n2 reaper SteamLaunch AppId=108600 -- game')
case('agent working', False, agents={'x': 'working'})
case('agent working, 30 min passed', True, agents={'x': 'working'}, over=1810)
case('machine woken 5 min ago', False, wokeago=300)
case('turned off by hand', False, manual=True)
case('agents would not stop', False, state='stuck')
sys.exit(bool(failed))
