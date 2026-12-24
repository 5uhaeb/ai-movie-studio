"""Mix the trailer sound from recorded CC0 files. Nothing here is synthesised: files are only cut, levelled and placed.

  python mix.py AUDIO_DIR OUT.wav
"""
import json
import subprocess
import sys
from pathlib import Path
import numpy as np

SR, BAR, FPS = 48000, 60 / 70 * 4, 24
END = round(16.1 * BAR * FPS) / FPS
A = Path(sys.argv[1])
SYNC = json.loads((A / 'sync.json').read_text())
b = BAR / 4


def load(f):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(A / f), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, 2).copy()


mix = np.zeros((int((END + 1) * SR), 2), np.float32)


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
    x = x[:len(mix) - i] * 10 ** (db / 20)
    mix[i:i + len(x)] += x * (min(1, 1 - pan), min(1, 1 + pan))


def cut(n):
    return round(n * BAR * FPS) / FPS                  # same rounding as the picture


# music: bars 4 to 20 of the track, so its rise lands on K'darr and its full theme on the five
m = load('music.ogg')[int(4 * BAR * SR):]
t = np.arange(len(m)) / SR
env = np.interp(t, [0, 1.2, cut(5) - .7, cut(5) - .05, cut(5), cut(13), cut(13) + b, cut(14) - .5, cut(14) - .12, cut(14), END - 3.6, END - .15],
                [0, 1.5, 1.5, .5, 1.3, 1.1, .5, .32, .05, 1.1, .95, 0])
m = (m * env[:, None])[:len(mix)]

put('redeclipse_wind', 0, -7, length=cut(3) + .4, fade=1.2)
put('bass-rumble-long', .4, -7)
put('cinematic-drum-big', cut(1), -4)
for k in (.25, .62, 1.964, 2.334):                     # KRON's heartbeat, with his veins
    put('boom-hit-soft', cut(1) + k, -4 if k in (.25, 1.964) else -8)
put('boom-hit-medium', cut(2), -4)
put('cinematic-metal-big', cut(2) + 1.714, -4, .25)
put('riser-1s-soft', cut(3), -12)
put('shimmer-long-soft', cut(3) + .15, -8)
put('shimmer-short-bright', cut(3) + 1.714, -3, .1)
put('boom-hit-medium', cut(4), -5)
put('digital-static', cut(4) + b, -12, length=1.6, fade=.08)
put('mechanical-lock-heavy', cut(4) + 2 * b, 3)
put('impact-heavy-hard', cut(4) + 2 * b, -3)
put('mechanical-latch-heavy', cut(4) + 2.5 * b, 4, -.15)
put('impact-heavy-firm', cut(4) + 2.5 * b, -3, .15)
put('cinematic-metal-massive', cut(4) + 3 * b, -4)
put('reverse-whoosh-long-strong', cut(5), -3)
put('cinematic-thunder-massive', cut(5), -1)
put('boom-hit-strong', cut(5) + 2 * b, -3)
put('cinematic-slam-big', cut(5) + 3 * b, -2)
put('boom-hit-soft', cut(6), -4)
for i in range(5):
    put('whoosh-slow-medium', cut(6) + .55 + .13 * i, -7 - i, -.5 + .25 * i)
put('riser-2s-strong', cut(7), -7)
HITS = {7: 'cinematic-drum-big', 8: 'cinematic-slam-big', 9: 'cinematic-drum-big', 10: 'cinematic-slam-massive', 11: 'cinematic-thunder-big'}
for n, hit in HITS.items():
    c = cut(n) + 1.5 * b
    put('bass-sub-drop-short', cut(n) + .12, -5)       # the shared pulse
    put('riser-1s-strong', c, -10)
    put(hit, c, -2)
    put('whoosh-slow-hard', c + .06, -6)
put('spell_fire_01', cut(7) + .3, -8, -.2)
put('spell_fire_04', cut(7) + 1.5 * b, -5, .2)
put('rain', cut(8), -8, length=1.5 * b, fade=.04)
put('splash_01', cut(8) + 1.5 * b, -5)
put('whoosh-medium-hard', cut(9) + 1.5 * b + .5, -7, .4)
put('whoosh-medium-hard', cut(9) + 1.5 * b + .95, -9, -.4)
put('impact-deep-hard', cut(10) + 1.5 * b + .05, -3)
put('rain', cut(11), -13, length=1.5 * b, fade=.04)
put('cinematic-drum-massive', cut(12), -2)
for d, pan in ((.12, .5), (.24, -.3), (.36, .3), (.5, 0)):
    put('impact-deep-firm', cut(12) + d * .9, -5, pan)
put('bass-sub-drop-long', cut(13), -2)
put('bass-rumble-medium', cut(13) + .3, -4)
put('boom-hit-strong', cut(13) + 2.2 * b, -3)
put('reverse-whoosh-long-strong', cut(14) - .1, -1)
put('cinematic-slam-massive', cut(14), 0)
put('boom-drop-strong', cut(14), -2)
for i in range(5):
    put('shimmer-short-soft', cut(14) + .75 + .06 * i, -9, -.5 + .25 * i)

mix += m
n = int(END * SR)
out = mix[:n]
# overall shape: a quiet opening, a step up at K'darr, full level for the five, a held breath before the title
T = np.arange(n) / SR
db = np.interp(T, [0, cut(3), cut(5) - .1, cut(5), cut(6), cut(7), cut(7) + 1.5 * b, cut(13), cut(13) + b, cut(14) - .05, cut(14)], [-11, -9, -7, -2, -5, -3, 0, 0, -4, -4, 1])
out = out * (10 ** (db / 20))[:, None]
out[-int(.6 * SR):] *= np.linspace(1, 0, int(.6 * SR))[:, None]
raw = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af',
                        'highpass=f=24,acompressor=threshold=-14dB:ratio=1.8:attack=15:release=180:makeup=1.5', '-c:a', 'pcm_f32le', sys.argv[2] + '.pre.wav'], stdin=subprocess.PIPE)
raw.communicate(out.astype(np.float32).tobytes())
f = 'loudnorm=I=-15:TP=-1.5:LRA=14'
j = subprocess.run(['ffmpeg', '-hide_banner', '-i', sys.argv[2] + '.pre.wav', '-af', f + ':print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
j = json.loads(j[j.rindex('{'):])
gain = min(-15 - float(j['input_i']), 12)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', sys.argv[2] + '.pre.wav', '-af', f'volume={gain}dB,alimiter=limit=0.8:level=false:attack=3:release=80', '-ar', str(SR), '-c:a', 'pcm_s24le', sys.argv[2]], check=True)
Path(sys.argv[2] + '.pre.wav').unlink()
print('input', j['input_i'], 'LUFS, gain', round(gain, 1), 'dB')
