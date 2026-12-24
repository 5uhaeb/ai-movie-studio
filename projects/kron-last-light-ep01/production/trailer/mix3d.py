"""Sound for trailer v2: recorded CC0 music and effects plus the spoken lines, with the bed lowered under speech.

  python mix3d.py AUDIO_DIR OUT.wav
"""
import json
import subprocess
import sys
from pathlib import Path
import numpy as np

SR, BAR, FPS = 48000, 60 / 70 * 4, 24
END = round(17.1 * BAR * FPS) / FPS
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


# music from bar 3 of the track: its rise lands on K'darr, its full theme on the five
m = load('music.ogg')[int(3 * BAR * SR):]
m = np.pad(m, ((0, max(0, N - len(m))), (0, 0)))[:N]
T = np.arange(N) / SR
m *= np.interp(T, [0, 1.2, cut(6) - .7, cut(6) - .05, cut(6), cut(14), cut(14) + b, cut(15) - .5, cut(15) - .12, cut(15), END - 3.6, END - .15],
               [0, 1.5, 1.5, .5, 1.3, 1.1, .5, .32, .05, 1.1, .95, 0])[:, None]

put('redeclipse_wind', 0, -7, length=cut(6) + .4, fade=1.2)
put('bass-rumble-long', .4, -9)
put('cinematic-drum-big', cut(1), -4)
put('mechanical-latch-heavy', cut(1) + 2.45, 1, .3)    # Rygor's chain
put('boom-hit-soft', cut(1) + 2.45, -6)
put('boom-hit-medium', cut(2), -5)
put('digital-static', cut(2) + b, -12, length=1.6, fade=.08)
put('mechanical-lock-heavy', cut(2) + 2 * b, 3)
put('impact-heavy-hard', cut(2) + 2 * b, -3)
put('mechanical-latch-heavy', cut(2) + 2.5 * b, 4, -.15)
put('impact-heavy-firm', cut(2) + 2.5 * b, -3, .15)
put('cinematic-metal-massive', cut(2) + 3 * b, -4)
put('riser-1s-soft', cut(3), -12)
put('shimmer-long-soft', cut(3) + .15, -8)
put('shimmer-short-bright', cut(3) + 1.75, -3, .1)
for i in range(4):                                     # KRON's steps, one per beat
    put('boom-hit-soft', cut(4) + .227 + i * .855, -5 + i)
put('cinematic-metal-big', cut(4), -10, .25)
put('boom-hit-soft', cut(5) + .02, -5)
put('reverse-whoosh-long-strong', cut(6), -3)
put('cinematic-thunder-massive', cut(6), -2)
put('boom-hit-strong', cut(6) + 1.5 * b, -5)
put('cinematic-slam-big', cut(6) + 3 * b, -2)
put('boom-hit-soft', cut(7), -4)
for i in range(5):
    put('whoosh-slow-medium', cut(7) + .55 + .13 * i, -8 - i, -.5 + .25 * i)
put('riser-2s-strong', cut(8), -7)
HITS = {8: 'cinematic-drum-big', 9: 'cinematic-slam-big', 10: 'cinematic-drum-big', 11: 'cinematic-slam-massive', 12: 'cinematic-thunder-big'}
for n, hit in HITS.items():
    c = cut(n) + 2 * b
    put('bass-sub-drop-short', cut(n) + .12, -6)
    put('riser-1s-strong', c, -10)
    put(hit, c, -2)
    put('whoosh-slow-hard', c + .22, -5)               # weapon swing
put('spell_fire_01', cut(8) + .3, -9, -.2)
put('spell_fire_04', cut(8) + 2 * b, -5, .2)
put('rain', cut(9), -10, length=2 * b, fade=.04)
put('splash_01', cut(9) + 2 * b, -5)
put('whoosh-medium-hard', cut(10) + 2 * b + .55, -7, .4)
put('impact-deep-hard', cut(11) + 2 * b + .28, -3)
put('rain', cut(12), -14, length=2 * b, fade=.04)
put('cinematic-drum-massive', cut(13), -2)
for d, pan in ((.12, .5), (.24, -.3), (.36, .3), (.5, 0)):
    put('impact-deep-firm', cut(13) + d * .9, -5, pan)
put('bass-sub-drop-long', cut(14), -2)
put('bass-rumble-medium', cut(14) + .3, -4)
put('boom-hit-strong', cut(14) + 1.95, -7)
put('reverse-whoosh-long-strong', cut(15) - .1, -1)
put('cinematic-slam-massive', cut(15), 0)
put('boom-drop-strong', cut(15), -2)
for i in range(5):
    put('shimmer-short-soft', cut(15) + .75 + .06 * i, -9, -.5 + .25 * i)

# spoken lines: (bar, seconds in, level in dB, pan). Must match VO in trailer3d.py
VO = {'vaelen': (0, .45, -1, 0), 'rygor': (1, 1.35, 0, 0), 'kron1': (5, .30, 0, 0), 'kron2': (5, 1.15, 0, 0), 'kdarr1': (6, .42, 4, 0), 'kron3': (7, .40, 1, -.1), 'kron4': (7, 1.30, 1, -.1),
      'jake': (8, .38, 3.5, 0), 'adrian': (9, .16, 3.5, 0), 'jiho': (10, .42, 3.5, 0), 'rudrani': (11, .36, 3.5, 0), 'marcus': (12, .16, 3.5, 0), 'kdarr2': (14, 1.95, 1, 0)}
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
master = np.interp(T, [0, cut(3), cut(6) - .1, cut(6), cut(7), cut(8), cut(8) + 2 * b, cut(14), cut(14) + b, cut(15) - .05, cut(15)], [-9, -8, -7, -2, -5, -3, 0, 0, -4, -4, 1])[:, None]
deep = np.interp(T, [cut(6) - .1, cut(6), cut(14) - .1, cut(14)], [9, 18, 18, 9])[:, None]      # the full theme needs a deeper step back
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
