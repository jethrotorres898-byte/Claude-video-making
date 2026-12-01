"""Soundtrack for "Falling in love makes it harder to focus": the creator's ElevenLabs narration (voice.wav from
voice.py), Zaxschool's music and real recorded effects from Mixkit, romantic music for the experiment, and the three
Pixabay effects the creator picked (a heartbeat, an anime "wow" and a laugh); see SOUNDS.md and fetch_sounds.py.
Every effect is lined up by its own onset, so hits land on the words; all times come from cues.py, the same timing
edit.py animates to.

Usage: python sound.py out.wav [--no-voice]
"""
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
from cues import END, START, T  # noqa: E402
from synth import SR, Mix, write_wav  # noqa: E402

_cache = {}


def load(name, stereo=False):
    key = (name, stereo)
    if key not in _cache:
        pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'sfx', name), '-ac', '2' if stereo else '1',
                              '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
        x = np.frombuffer(pcm, np.float32).astype(np.float64)
        _cache[key] = x.reshape(-1, 2).T.copy() if stereo else x
    return _cache[key]


def _rms_frames(x):
    m = x if x.ndim == 1 else x.mean(axis=0)
    hop = SR // 100
    n = len(m) // hop
    return np.sqrt((m[: n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12)


def onset(x, frac=0.1):
    rms = _rms_frames(x)
    return float(np.argmax(rms > frac * rms.max())) / 100


def level(x):
    rms = _rms_frames(x)
    return float(np.sqrt(np.mean(rms[rms > 0.1 * rms.max()] ** 2)))


def cut(x, start=0.0, dur=None, fade_in=0.01, fade_out=0.04):
    i0 = int(start * SR)
    i1 = x.shape[-1] if dur is None else min(x.shape[-1], i0 + int(dur * SR))
    y = x[..., i0:i1].copy()
    fi, fo = max(1, int(fade_in * SR)), max(1, int(fade_out * SR))
    y[..., :fi] *= np.linspace(0, 1, fi)
    y[..., -fo:] *= np.linspace(1, 0, fo)
    return y


def build(with_voice=True):
    DUR = END
    m = Mix(DUR)

    def fx(name, t, gain=1.0, pan=0.0, start=0.0, dur=None, align=True, fade_out=0.04):
        """Places a recording so its onset lands on t (or its start, with align=False), at a gain relative to a
        common loudness for all effects."""
        x = load(name)
        piece = cut(x, start, dur, fade_out=fade_out)
        lead = onset(piece) if align else 0.0
        m.add('sfx', piece * (0.1 / (level(x) + 1e-9)) * gain, t - lead, 1.0, pan)

    def amb(name, t0, t1, gain=1.0, offset=0.0, fade=0.4):
        """A stereo ambience bed from t0 to t1 with soft fades."""
        x = load(name, stereo=True)
        n = int((t1 - t0) * SR)
        i0 = int(offset * SR)
        seg = np.tile(x, (1, int(np.ceil((i0 + n) / x.shape[1])) + 1))[:, i0:i0 + n].copy()
        f = int(fade * SR)
        seg[:, :f] *= np.linspace(0, 1, f)
        seg[:, -f:] *= np.linspace(1, 0, f)
        b = m.bus('amb')
        i = int(t0 * SR)
        k = min(seg.shape[1], m.n - i)
        b[:, i:i + k] += seg[:, :k] * (0.1 / (level(x) + 1e-9)) * gain

    def whoosh(at, gain=0.5, fast=False):
        """A whoosh whose loudest moment lands just after `at` (a cut, or something flying past)."""
        x = load('whoosh_fast.wav' if fast else 'whoosh_air.wav')
        peak = float(np.argmax(np.abs(x))) / SR
        m.add('sfx', x * (0.1 / (level(x) + 1e-9)) * gain, at + 0.04 - peak, 1.0, 0.0)

    # ---- music: Zaxschool's track, swapped for romantic music while Jax listens with headphones, and its own ending
    # under the call to action ----
    mb = m.bus('music')

    def music_seg(track, t0, t1, offset, fade_in=0.02, fade_out=0.05, gain=1.0):
        x = load(track, stereo=True)
        n = int((t1 - t0) * SR)
        seg = x[:, int(offset * SR):int(offset * SR) + n] * gain
        n = seg.shape[1]
        fi, fo = max(1, int(fade_in * SR)), max(1, int(fade_out * SR))
        seg[:, :fi] *= np.linspace(0, 1, fi)
        seg[:, -fo:] *= np.linspace(1, 0, fo)
        i = int(t0 * SR)
        mb[:, i:i + n] += seg[:, :m.n - i]

    music = load('music.mp3', stereo=True)
    romance = load('romantic.mp3', stereo=True)
    rgain = float(np.clip(np.sqrt(np.mean(music[:, :int(30 * SR)] ** 2)) / (np.sqrt(np.mean(romance[:, int(9 * SR):int(15 * SR)] ** 2)) + 1e-9),
                          0.5, 3.0)) * 1.15
    m1 = START['music'] + 0.05
    music_seg('music.mp3', 0.0, m1, 0.4, 0.02, 0.35)
    music_seg('romantic.mp3', START['music'] - 0.1, START['test'] + 0.2, 9.0, 0.4, 0.35, gain=rgain)
    tail = music.shape[1] / SR
    music_seg('music.mp3', START['test'], START['cta'], 0.4 + m1, 0.4, 0.2)
    music_seg('music.mp3', START['cta'], DUR, tail - (DUR - START['cta']), 0.25, 0.3, gain=2.2)

    # ---- ambience: the class chatting around them ----
    amb('school_voices.mp3', 0.0, START['study'] + 0.1, 0.3, offset=20.0)
    amb('school_voices.mp3', START['easy'] - 0.05, START['result'] + 0.1, 0.3, offset=40.0)
    amb('school_voices.mp3', START['class'] - 0.05, DUR, 0.28, offset=60.0)

    # ---- 1: heart eyes, the focus meter draining, "scientists tested it" ----
    fx('heartbeat.mp3', 0.15, 0.9, -0.2, start=0.3, dur=3.4, fade_out=0.8)
    fx('falling_whistle.wav', T['harder'] - 0.05, 0.6, 0.2, start=0.5, align=False, dur=1.1, fade_out=0.2)
    fx('bubble_pop.wav', T['scientists'] - 0.07, 0.8, 0.0)
    # ---- 2: the study on the board ----
    whoosh(START['study'], 0.4)
    fx('chalk_writing.wav', T['leiden'] - 0.05, 0.8, -0.2, start=0.5, dur=0.6)
    fx('chalk_writing.wav', T['fortythree'] - 0.05, 0.8, 0.2, start=1.2, dur=0.45)
    fx('sparkle.wav', T['fortythree'] + 0.3, 0.7, 0.3)
    fx('chalk_writing.wav', T['started1'] - 0.1, 0.7, 0.0, start=1.8, dur=0.8)
    # ---- 3: headphones on, then the memory ----
    whoosh(START['music'], 0.35)
    fx('sparkle_whoosh.wav', T['remember'] - 0.12, 0.8, 0.3)
    fx('heartbeat.mp3', T['remember'] + 0.3, 0.6, 0.2, start=0.3, dur=1.6, fade_out=0.5)
    # ---- 4: the Stroop test ----
    whoosh(START['test'], 0.4)
    fx('pop_click.wav', T['focus3'] - 0.05, 0.7, 0.0)
    fx('pop_click.wav', T['like3'] - 0.03, 0.8, 0.0)
    fx('bubble_pop.wav', T['say'] - 0.06, 0.6, 0.0)
    fx('pop_click.wav', T['word3_e'] - 0.1, 0.7, 0.0)
    # ---- 5: "Sounds easy, right?" - she waves, he blurts BLUE, buzzer ----
    whoosh(START['easy'], 0.35)
    tb, tz = T['right_e'] + 0.3, T['right_e'] + 0.5
    fx('bubble_pop.wav', tb, 0.8, -0.2)
    fx('buzzer.wav', tz, 1.3, 0.0)
    # ---- 6: the chart ----
    whoosh(START['result'], 0.4)
    fx('chalk_line.wav', START['result'] + 0.25, 0.8, -0.2)
    fx('falling_whistle.wav', T['more'], 0.7, 0.2, start=0.4, align=False, dur=2.0, fade_out=0.4)
    fx('bubble_pop.wav', T['worse'] - 0.05, 0.8, 0.3)
    # ---- 7: all that brain energy ----
    whoosh(START['brain'], 0.35)
    fx('heartbeat.mp3', START['brain'] + 0.2, 0.75, -0.2, start=0.3, dur=4.2, fade_out=1.0)
    fx('sparkle_whoosh.wav', T['probably'] - 0.22, 0.7, 0.3)
    fx('pop_click.wav', T['brain'] - 0.1, 0.7, 0.0)
    # ---- 8: "JAX!!", the class laughs, then she's smitten too ----
    whoosh(START['class'], 0.35)
    tj, tr = T['class'] - 0.45, T['its7'] - 0.05
    fx('pop_click.wav', START['class'] + 0.7, 0.5, -0.3)
    fx('bubble_pop.wav', tj, 0.9, -0.3)
    fx('laugh.mp3', tj + 0.3, 0.75, 0.0, start=0.3, dur=1.9, fade_out=0.5)
    fx('wow.mp3', tr + 0.05, 0.7, 0.2, dur=None)
    fx('sparkle.wav', tr, 0.7, -0.2)
    # ---- 9: call to action ----
    whoosh(START['cta'], 0.45, fast=True)
    fx('bubble_pop.wav', T['know'] - 0.05, 0.9, 0.0)
    fx('bubble_pop.wav', T['send'] - 0.05, 0.9, -0.3)
    fx('sparkle.wav', T['them8'] + 0.2, 0.7, 0.3)

    # ---- voice, ducking, mix (as in projects/all-nighter/sound.py) ----
    with wave.open(os.path.join(HERE, 'voice.wav')) as f:
        v0 = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float64) / 32768
        assert f.getframerate() == SR
    v0 *= 0.7 / (np.max(np.abs(v0)) + 1e-9)
    n = m.n
    v = np.zeros(n)
    v[:min(n, len(v0))] = v0[:n]
    hop = SR // 100
    rms = np.sqrt(np.convolve(v ** 2, np.ones(hop) / hop, mode='same'))
    env = np.zeros(n)
    acc = 0.0
    att, rel = 1 - np.exp(-1 / (0.02 * SR)), 1 - np.exp(-1 / (0.35 * SR))
    target = np.clip(rms / (np.percentile(rms[rms > 1e-4], 70) + 1e-9), 0, 1)
    for i in range(0, n, 64):
        acc += (att if target[i] > acc else rel) * 64 * (target[i] - acc)
        env[i:i + 64] = min(1.0, max(0.0, acc))
    vr = np.sqrt(np.mean(v[v != 0] ** 2))
    mus = m.bus('music')
    mus *= (vr * 0.3 / (np.sqrt(np.mean(mus[:, np.any(mus != 0, axis=0)] ** 2)) + 1e-9)) * (1 - 0.55 * env)
    sfx = m.bus('sfx') * (vr * 2.2)
    ab = m.bus('amb') * (vr * 1.2) * (1 - 0.3 * env)
    out = mus + sfx + ab
    if with_voice:
        out = out + np.stack([v, v])
    L = np.max(np.abs(v)) * 1.5
    k = 0.75
    a = np.abs(out)
    over_ = a > k * L
    out[over_] = np.sign(out[over_]) * (k * L + (1 - k) * L * np.tanh((a[over_] - k * L) / ((1 - k) * L)))
    fade = np.ones(n)
    fe = int(DUR * SR)
    fade[fe - int(0.3 * SR):fe] = np.linspace(1, 0, int(0.3 * SR))
    fade[fe:] = 0
    return (out * fade)[:, :fe]


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'mix.wav'
    mix = build('--no-voice' not in sys.argv)
    mix *= 0.89 / (np.max(np.abs(mix)) + 1e-9)
    write_wav(out, mix)
    print(f'wrote {out} ({mix.shape[1] / SR:.2f}s)')
