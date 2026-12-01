"""Soundtrack for "Late to class, he solved the unsolvable": the creator's ElevenLabs narration (voice.wav from
voice.py), real recorded effects and Jaxvu's music from Mixkit (sfx/, see SOUNDS.md and fetch_sounds.py), and
ambience for each place. Every effect is lined up by its own onset, so hits land on the words; all times come from
cues.py, the same timing edit.py animates to.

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
BALLS = [T['harder'] - 0.6 + 0.62 * k for k in range(5)]   # as in edit.py
SLIDES = [T['pile'] + 0.1 + 0.18 * k for k in range(4)]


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
        x = load(name)
        piece = cut(x, start, dur, fade_out=fade_out)
        lead = onset(piece) if align else 0.0
        m.add('sfx', piece * (0.1 / (level(x) + 1e-9)) * gain, t - lead, 1.0, pan)

    def amb(name, t0, t1, gain=1.0, offset=0.0, fade=0.4):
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
        x = load('whoosh_fast.wav' if fast else 'whoosh_air.wav')
        peak = float(np.argmax(np.abs(x))) / SR
        m.add('sfx', x * (0.1 / (level(x) + 1e-9)) * gain, at + 0.04 - peak, 1.0, 0.0)

    # ---- music: Jaxvu's track under the whole story, dropping out for the knocking at the door, and its real
    # ending under the call to action ----
    music = load('music.mp3', stereo=True)
    mb = m.bus('music')

    def music_seg(t0, t1, offset, fade_in=0.02, fade_out=0.05, gain=1.0):
        n = int((t1 - t0) * SR)
        seg = music[:, int(offset * SR):int(offset * SR) + n] * gain
        n = seg.shape[1]
        fi, fo = max(1, int(fade_in * SR)), max(1, int(fade_out * SR))
        seg[:, :fi] *= np.linspace(0, 1, fi)
        seg[:, -fo:] *= np.linspace(1, 0, fo)
        i = int(t0 * SR)
        mb[:, i:i + n] += seg[:, :m.n - i]

    hush = T['banging'] - 0.1
    music_seg(0.0, hush, 0.4, 0.02, 0.3)
    music_seg(START['reveal'] + 0.1, START['cta'], 0.4 + hush, 0.6, 0.2)
    tail = music.shape[1] / SR
    music_seg(START['cta'], DUR, tail - (DUR - START['cta']), 0.25, 0.3, gain=2.2)

    # ---- ambience ----
    amb('school_voices.mp3', 0.0, START['days'] + 0.1, 0.3, offset=20.0)
    amb('crickets.mp3', START['days'] - 0.1, START['sorry'] + 0.2, 0.6)
    amb('school_voices.mp3', START['sorry'] - 0.1, START['door'] + 0.1, 0.25, offset=5.0)
    amb('birds.wav', START['door'] - 0.1, START['solved'] + 0.2, 1.2)
    amb('school_voices.mp3', START['phd'] - 0.1, START['cta'] + 0.1, 0.25, offset=12.0)
    amb('school_voices.mp3', START['cta'] - 0.1, DUR, 0.3, offset=30.0)

    # ---- 1: the door bangs open and he hurries in ----
    tl = T['late0'] - 0.12
    fx('door_slam.wav', tl, 3.5, -0.4)
    whoosh(tl + 0.3, 0.45, fast=True)
    fx('sparkle.wav', T['two0'], 0.7, 0.2)
    fx('pop_click.wav', T['nobody0'], 0.6, 0.3)
    # ---- 2-3: his name; copying the problems off the board ----
    whoosh(START['name'], 0.4)
    fx('pencil_scribble.wav', START['name'] + 0.15, 0.6, 0.2, dur=1.2)
    fx('bubble_pop.wav', T['george1'] - 0.03, 0.8, 0.0)
    fx('bubble_pop.wav', T['berkeley'] - 0.08, 0.6, 0.2)
    whoosh(START['board'], 0.4)
    fx('chalk_writing.wav', T['saw'] - 0.05, 0.8, -0.2, start=1.0, dur=0.6)
    fx('pencil_fast.wav', T['board'], 0.7, 0.3, dur=1.0)
    fx('pop_click.wav', T['homework2'] - 0.08, 0.8, 0.0)
    # ---- 4: up all night: crumpled tries, the clock spinning, then "sorry" ----
    whoosh(START['days'], 0.4)
    fx('pencil_scribble.wav', START['days'] + 0.1, 0.5, -0.2, dur=0.9)
    for k, tb in enumerate(BALLS):
        fx('paper_crumple.wav', tb - 0.1, 0.9, 0.4 if k % 2 == 0 else -0.4)
    fx('clock_fast.wav', T['few'] - 0.25, 2.0, 0.2, dur=START['sorry'] - T['few'] + 0.3)
    fx('bubble_pop.wav', T['few'] - 0.12, 0.6, 0.0)
    whoosh(START['sorry'], 0.35)
    fx('paper_slide.wav', START['sorry'] + 0.2, 0.9, 0.0)
    fx('bubble_pop.wav', T['sorry'] - 0.12, 0.8, 0.2)
    # ---- 5: onto the giant pile ----
    whoosh(START['pile'], 0.4)
    whoosh(T['giant'] - 0.25, 0.45, fast=True)
    fx('paper_pour.wav', T['giant'] - 0.05, 1.1, 0.0, dur=1.6, fade_out=0.3)
    for k, ts in enumerate(SLIDES):
        fx('paper_slide.wav', ts, 0.7, 0.4 if k % 2 else -0.4)
    # ---- 6-7: Sunday, 8 a.m.: the clock, the knocking, the news ----
    whoosh(START['door'], 0.35)
    fx('snore.wav', START['door'] + 0.2, 1.0, 0.3, start=0.6, dur=T['banging'] - START['door'] - 0.3, fade_out=0.2)
    fx('clock_chime.wav', T['eight'], 0.9, -0.3, dur=1.6, fade_out=0.5)
    fx('door_knock.wav', T['banging'] - 0.05, 2.6, 0.3)
    fx('door_knock.wav', T['banging'] + 0.75, 2.6, 0.3)
    fx('record_scratch.wav', T['banging'] + 0.2, 0.9, 0.0, dur=0.5)
    fx('drum_impact.wav', T['unsolved6'] - 0.02, 1.4, 0.0, dur=1.3)
    fx('stamp.wav', T['unsolved6'] - 0.02, 1.2, 0.0)
    # ---- 8: he just solved them ----
    whoosh(START['solved'], 0.4)
    fx('chalk_line.wav', T['solved7'] - 0.05, 1.0, -0.3)
    fx('chalk_line.wav', T['solved7'] + 0.2, 1.0, 0.3)
    fx('sparkle.wav', T['so7'], 0.8, 0.3)
    # ---- 9: the binder and the cap ----
    whoosh(START['phd'], 0.4)
    fx('bubble_pop.wav', T['binder'] - 0.05, 0.8, 0.3)
    fx('falling_whistle.wav', T['phd'] - 0.75, 0.9, -0.2, start=0.5, align=False, dur=0.7)
    fx('pop_click.wav', T['phd'] - 0.15, 0.9, -0.2)
    fx('applause.wav', T['thesis'] - 0.1, 1.2, 0.0, dur=START['cta'] - T['thesis'] + 0.4, fade_out=0.5)
    fx('coin.wav', T['thesis'], 0.6, 0.3, dur=0.8)
    # ---- 10: call to action ----
    whoosh(START['cta'], 0.45, fast=True)
    fx('bubble_pop.wav', T['tag'] - 0.05, 0.9, 0.0)
    fx('bubble_pop.wav', T['tag'] + 0.12, 0.7, 0.4)
    fx('sparkle.wav', T['smart'] - 0.08, 0.7, -0.3)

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
