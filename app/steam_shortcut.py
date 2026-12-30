#!/usr/bin/python3
"""Adds or removes the Vibe Mode shortcut in Steam. Steam must be closed, or it overwrites the file.
Usage: steam_shortcut.py add|remove"""
import glob, os, shutil, struct, sys, time, zlib
APP = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(APP)
STEAM = os.environ.get('STEAM_DIR', os.path.expanduser('~/.local/share/Steam'))
NAME = 'Vibe Mode'; EXE = f'"{APP}/open.sh"'
APPID = zlib.crc32((EXE + NAME).encode()) | 0x80000000
ART = {'portrait': 'p', 'landscape': '', 'hero': '_hero'}

def read(b, i=0):
    d = {}
    while b[i] != 8:
        t = b[i]; e = b.index(0, i + 1); k = b[i+1:e].decode('utf8', 'surrogateescape'); i = e + 1
        if t == 0: d[k], i = read(b, i)
        elif t == 1: e = b.index(0, i); d[k] = b[i:e].decode('utf8', 'surrogateescape'); i = e + 1
        elif t == 2: d[k] = struct.unpack('<I', b[i:i+4])[0]; i += 4
        else: raise ValueError(f'unknown field type {t}')
    return d, i + 1

def write(d):
    o = b''
    for k, v in d.items():
        kb = k.encode('utf8', 'surrogateescape') + b'\0'
        if isinstance(v, dict): o += b'\0' + kb + write(v)
        elif isinstance(v, int): o += b'\2' + kb + struct.pack('<I', v)
        else: o += b'\1' + kb + v.encode('utf8', 'surrogateescape') + b'\0'
    return o + b'\x08'

def ours(v): return v.get('Exe', v.get('exe')) == EXE

def change(config, add):
    f = f'{config}/shortcuts.vdf'; d = {'shortcuts': {}}
    if os.path.exists(f):
        data = open(f, 'rb').read(); d, _ = read(data)
        if write(d) != data: sys.exit(f'{f} has something this script does not understand. Nothing was changed.')
        shutil.copy2(f, f'{ROOT}/shortcuts.backup.{os.path.basename(os.path.dirname(config))}.{int(time.time())}.vdf')
    elif not add: return
    keep = [v for v in d['shortcuts'].values() if not ours(v)]
    old = next((v for v in d['shortcuts'].values() if ours(v)), {})
    if add: keep.append({'appid': APPID, 'AppName': NAME, 'Exe': EXE, 'StartDir': f'"{APP}/"', 'icon': f'{APP}/art/icon.png', 'ShortcutPath': '', 'LaunchOptions': '',
        'IsHidden': 0, 'AllowDesktopConfig': 1, 'AllowOverlay': 1, 'OpenVR': 0, 'Devkit': 0, 'DevkitGameID': '', 'DevkitOverrideAppID': 0,
        'LastPlayTime': 0, 'FlatpakAppID': '', 'sortas': '', 'tags': {}, **{k: v for k, v in old.items() if k in ('LastPlayTime', 'tags')}})
    d['shortcuts'] = {str(i): v for i, v in enumerate(keep)}
    with open(f + '.new', 'wb') as o: o.write(write(d))
    os.replace(f + '.new', f)
    grid = f'{config}/grid'; os.makedirs(grid, exist_ok=True)
    for name, suffix in ART.items():
        to = f'{grid}/{APPID}{suffix}.png'
        if add: shutil.copy(f'{APP}/art/{name}.png', to)
        elif os.path.exists(to): os.remove(to)

if __name__ == '__main__':
    if sys.argv[1:] not in (['add'], ['remove']): sys.exit(__doc__)
    accounts = [c for c in glob.glob(f'{STEAM}/userdata/[1-9]*/config')]
    if not accounts: sys.exit('No Steam account found. Sign in to Steam once, then run this again.')
    for c in accounts: change(c, sys.argv[1] == 'add')
    print(f'Steam shortcut: {sys.argv[1]} done for {len(accounts)} account(s)')
