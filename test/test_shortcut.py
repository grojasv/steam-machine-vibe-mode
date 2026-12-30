"""Adding and removing the Steam shortcut, on made-up Steam folders: python3 test/test_shortcut.py"""
import os, shutil, struct, subprocess, sys, tempfile
sys.dont_write_bytecode = True
T = tempfile.mkdtemp(); root = f'{T}/vibe-mode'
shutil.copytree(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../app'), f'{root}/app')
sys.path.insert(0, f'{root}/app'); import steam_shortcut as S
def run(what): return subprocess.run([sys.executable, '-B', f'{root}/app/steam_shortcut.py', what], env={**os.environ, 'STEAM_DIR': f'{T}/steam'}, capture_output=True, text=True)
def names(c): return [v['AppName'] for v in S.read(open(f'{c}/shortcuts.vdf', 'rb').read())[0]['shortcuts'].values()]
used, new = f'{T}/steam/userdata/111/config', f'{T}/steam/userdata/222/config'
assert run('add').returncode, 'no Steam account: must stop'
os.makedirs(used); os.makedirs(new)
before = S.write({'shortcuts': {'0': {'appid': 7, 'AppName': 'My game', 'Exe': '"/x"', 'tags': {'0': 'fun'}}}})
open(f'{used}/shortcuts.vdf', 'wb').write(before)
for _ in 1, 2: assert run('add').returncode == 0          # twice: must not add it twice
assert names(used) == ['My game', 'Vibe Mode'] and names(new) == ['Vibe Mode']
assert len(os.listdir(f'{new}/grid')) == 3
assert run('remove').returncode == 0
assert open(f'{used}/shortcuts.vdf', 'rb').read() == before and names(new) == [] and not os.listdir(f'{new}/grid')
odd = before[:-2] + b'\x07odd\0' + struct.pack('<Q', 1) + b'\x08\x08'
open(f'{used}/shortcuts.vdf', 'wb').write(odd)
assert run('add').returncode and open(f'{used}/shortcuts.vdf', 'rb').read() == odd, 'unknown data: must not touch it'
shutil.rmtree(T); print('PASS shortcut added once, removed cleanly, unknown files left alone')
