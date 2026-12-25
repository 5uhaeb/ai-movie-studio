"""Sound for the 20 second scene (scene3d.py): recorded CC0 music and effects plus the spoken lines, with the bed lowered under speech.

  python mix_scene.py AUDIO_DIR OUT.wav
"""
import json
import subprocess
import sys
from pathlib import Path
import numpy as np

SR, BAR, FPS = 48000, 60 / 70 * 4, 24
END = round(6.5 * BAR * FPS) / FPS
A = Path(sys.argv[1])
SYNC = json.loads((A / 'sync.json').read_text())
b = BAR / 4
N = int(END * SR)


def load(f):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(A / f), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, 2).copy()


sfx = np.zeros((N + SR, 2), np.float32)


def put(name, at, db=0., pan=0., length=None, fade=.25):
    x = load(f'{name}.wav' if (A / f'{name}.wav').exists() else f'{name}.ogg')
    if length:
        x = np.tile(x, (int(length * SR / len(x)) + 1, 1))[:int(length * SR)]
        n = int(fade * SR)
        x[:n] *= np.linspace(0, 1, n)[:, None]
        x[-n:] *= np.linspace(1, 0, n)[:, None]
    i = int((at - SYNC.get(name, 0)) * SR)
    if i < 0:
        x, i = x[-i:], 0
    x = x[:len(sfx) - i] * 10 ** (db / 20)
    sfx[i:i + len(x)] += x * (min(1, 1 - pan), min(1, 1 + pan))


def cut(n):
    return round(n * BAR * FPS) / FPS


# music from bar 7 of the track: its rise lands on K'rolak, its full theme on the five
m = load('music.ogg')[int(7 * BAR * SR):]
m = np.pad(m, ((0, max(0, N - len(m))), (0, 0)))[:N]
T = np.arange(N) / SR
m *= np.interp(T, [0, .5, cut(4) - .5, cut(4) - .05, cut(4), cut(5.1) - .1, cut(5.1) + .2, cut(5.75) - .3, cut(5.75) - .08, cut(5.75), END - 1.6, END - .1],
               [0, 1.5, 1.4, .5, 1.3, 1.2, .35, .3, .05, 1.1, .9, 0])[:, None]

put('redeclipse_wind', 0, -6, length=cut(1) + .2, fade=.8)
put('bass-rumble-long', .1, -7)
put('cinematic-thunder-massive', .15, -5)
put('cinematic-drum-big', cut(1), -4)
put('spell_fire_01', cut(1) + .1, -10, -.3)
put('spell_fire_04', cut(1) + 1.6, -11, .3)
put('cinematic-metal-big', cut(2), -4)
put('boom-hit-strong', cut(2), -6)
put('mechanical-lock-heavy', cut(2) + .45, 1, -.2)
put('mechanical-latch-heavy', cut(2) + .75, 0, -.2)
put('digital-static', cut(2) + .9, -14, -.3, length=1.4, fade=.2)
put('riser-2s-strong', cut(2.7), -5)
put('whoosh-slow-hard', cut(3) - .06, 0, -.2)
put('spell_fire_04', cut(3), 0, -.2)
put('cinematic-slam-big', cut(3), -1)
put('impact-deep-hard', cut(3) + .05, -4)
for i, (hit, pan) in enumerate((('impact-heavy-firm', -.3), ('impact-deep-firm', .3), ('impact-heavy-firm', -.2), ('impact-deep-hard', .2))):
    put(hit, cut(3.5 + i / 8), -4, pan)
    put('whoosh-medium-hard', cut(3.5 + i / 8) + .1, -9, -pan)
put('riser-1s-strong', cut(4), -8)
put('cinematic-drum-massive', cut(4), -1)
for i, pan in enumerate((0, .4, -.4, .7, -.7)):
    put('impact-deep-firm', cut(4) + .10 * i, -8, pan)
put('bass-sub-drop-long', cut(5.1), -2)
put('bass-rumble-medium', cut(5.1) + .1, -4)
put('boom-hit-strong', cut(5.1) + .75, -8)
put('reverse-whoosh-long-strong', cut(5.75) - .05, -3)
put('cinematic-slam-massive', cut(5.75), 0)
put('boom-drop-strong', cut(5.75), -3)

# spoken lines: (bar, seconds in, level in dB, pan). Must match lips() in scene3d.py and CAP in finish3d.py
VO = {'kdarr1': (0, .5, 2, 0), 'jake': (1, 1.2, 2, 0), 'kdarr2': (5.1, .75, 1, 0)}
voice = np.zeros((N, 2), np.float32)
for name, (bar, at, db, pan) in VO.items():
    x = load(f'voices/{name}.wav')
    x *= .16 / np.sqrt(np.mean(x[np.abs(x).max(1) > .03] ** 2)) * 10 ** (db / 20)
    i = int((cut(bar) + at) * SR)
    x = x[:N - i]
    voice[i:i + len(x)] += x * (min(1, 1 - pan), min(1, 1 + pan))

# the bed steps back while someone speaks: open 80 ms early, close over a quarter second
w = SR // 100
lvl = np.sqrt((voice[:N // w * w].reshape(-1, w, 2) ** 2).mean((1, 2)))
on = np.convolve(lvl > .012, np.ones(17), 'same') > 0
g, duck = 0., []
for k in np.append(on[8:], [False] * 8):
    g += (float(k) - g) * (.22 if k else .06)
    duck.append(g)
duck = np.interp(T, np.arange(len(duck)) * w / SR, duck)[:, None]
master = np.interp(T, [0, cut(1), cut(2), cut(4), cut(5.1), cut(5.1) + .3, cut(5.75) - .05, cut(5.75)], [-5, -4, -2, 0, 0, -4, -4, 1])[:, None]
deep = np.full((N, 1), 12.)
bed = (m * 10 ** (-deep * duck / 20) + sfx[:N] * 10 ** ((2 - deep) * duck / 20)) * 10 ** (master / 20)


def run(x, out, *af):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', ','.join(af), '-ar', str(SR), '-c:a', 'pcm_f32le' if out.endswith('.f.wav') else 'pcm_s24le', out], stdin=subprocess.PIPE)
    p.communicate(x.astype(np.float32).tobytes())


def loud(f):
    j = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'loudnorm=print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(json.loads(j[j.rindex('{'):])['input_i'])


tmp = sys.argv[2] + '.f.wav'
run(bed, tmp, 'highpass=f=24', 'acompressor=threshold=-14dB:ratio=1.8:attack=15:release=180:makeup=1.5')
bed = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', tmp, '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)[:N]
bed = bed * 10 ** ((-16.5 - loud(tmp)) / 20)
out = bed + voice[:len(bed)]
out[-int(.6 * SR):] *= np.linspace(1, 0, int(.6 * SR))[:, None]
run(out, tmp, 'anull')
gain = -15 - loud(tmp)
run(out, sys.argv[2], f'volume={gain}dB', 'alimiter=limit=0.8:level=false:attack=3:release=80')
Path(tmp).unlink()


def band(x):                                           # speech range only
    f = np.fft.rfft(x.mean(1))
    q = np.fft.rfftfreq(len(x), 1 / SR)
    return 10 * np.log10((np.abs(f[(q > 300) & (q < 4000)]) ** 2).sum() + 1e-9)


for name, (bar, at, *_) in VO.items():
    i = int((cut(bar) + at) * SR)
    j = i + len(load(f'voices/{name}.wav')) - int(.6 * SR)
    print(f'{name}: voice above bed {band(voice[i:j]) - band(bed[i:j]):.1f} dB')
print('gain', round(gain, 1), 'final', loud(sys.argv[2]), 'LUFS')
