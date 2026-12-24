"""Speak the trailer lines with Kokoro (open source, Apache 2.0). Temporary casting until the director chooses.

  python voices.py KOKORO_DIR OUT_DIR
"""
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

# id: (text, voice or blend, speed, language, status)
LINES = {
    'vaelen': ('He will show mercy. He always does.', {'bm_george': .6, 'bm_fable': .4}, .86, 'en-gb', 'script, shot 01'),
    'rygor': ('Then it is done.', {'am_fenrir': .6, 'am_onyx': .4}, .95, 'en-us', 'script, shot 01'),
    'kron1': ('Go.', {'am_onyx': .7, 'am_michael': .3}, .75, 'en-us', 'script, shot 04'),
    'kron2': ('Let one thing here live.', {'am_onyx': .7, 'am_michael': .3}, .9, 'en-us', 'script, shot 04'),
    'kdarr1': ('The light is mine now.', {'bm_lewis': .6, 'bm_george': .4}, .95, 'en-gb', 'script, shot 06'),
    'kron3': ('No.', {'am_onyx': .7, 'am_michael': .3}, .75, 'en-us', 'script, shot 06'),
    'kron4': ('Theirs.', {'am_onyx': .7, 'am_michael': .3}, .72, 'en-us', 'script, shot 06'),
    'jake': ("I'm not leaving them.", {'am_puck': .6, 'am_michael': .4}, 1.0, 'en-us', 'NEW, trailer only'),
    'adrian': ("I won't take it. I'll ask.", {'am_liam': .5, 'bm_daniel': .5}, 1.08, 'en-us', 'NEW, trailer only'),
    'jiho': ("I've got you!", {'am_echo': .6, 'am_puck': .4}, 1.0, 'en-us', 'NEW, trailer only'),
    'rudrani': ('Stay in the car!', {'hf_alpha': .65, 'af_bella': .35}, 1.0, 'en-us', 'script, shot 10'),
    'marcus': ('All right. I see you.', {'bm_george': .5, 'bm_daniel': .5}, .98, 'en-gb', 'script, shot 11'),
    'kdarr2': ('Found you.', {'bm_lewis': .6, 'bm_george': .4}, .85, 'en-gb', 'script, shot 12'),
}

# pitch factor, then ffmpeg filters: bigger and darker for the warriors, a hollow space around K'darr
VOICE_FX = {
    'vaelen': (.94, 'aecho=0.9:0.6:60|113|190:0.22|0.16|0.10'),
    'rygor': (.86, 'bass=g=4:f=140,aecho=0.9:0.55:31|67:0.18|0.10'),
    'kron': (.90, 'bass=g=5:f=130,aecho=0.9:0.55:41|97|160:0.18|0.12|0.08'),
    'kdarr': (.84, 'bass=g=5:f=120,chorus=0.7:0.8:28|41:0.35|0.28:0.25|0.4:1.6|2.1,aecho=0.9:0.65:73|149|277:0.30|0.22|0.15'),
}

if __name__ == '__main__':
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    k = Kokoro(str(src / 'kokoro-v1.0.onnx'), str(src / 'voices-v1.0.bin'))
    dur = {}
    for n, (text, mix, speed, lang, _) in LINES.items():
        style = sum(k.get_voice_style(v) * w for v, w in mix.items())
        a, sr = k.create(text, voice=style.astype(np.float32), speed=speed, lang=lang)
        e = np.convolve(np.abs(a), np.ones(480) / 480, 'same')
        i = np.flatnonzero(e > .012 * max(1e-6, e.max() / .2))
        a = a[max(i[0] - 600, 0):i[-1] + 1800]
        a = a / np.sqrt(np.mean(a[np.abs(a) > .02] ** 2)) * .12
        raw = out / f'{n}.raw.wav'
        sf.write(raw, np.clip(a, -.98, .98), sr, subtype='PCM_16')
        who = n.rstrip('0123456789')
        pitch, fx = VOICE_FX.get(who, (1., 'aecho=0.9:0.5:23|37:0.10|0.07'))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-af', f'asetrate={int(sr * pitch)},aresample=48000,highpass=f=60,{fx},apad=pad_dur=0.6', '-ac', '1', str(out / f'{n}.wav')], check=True)
        raw.unlink()
        a, sr = np.zeros(int(len(a) / pitch)), sr
        dur[n] = round(len(a) / sr, 2)
    print(json.dumps(dur))
