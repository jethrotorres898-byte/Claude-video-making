"""Soundtrack for "Studying can make you dumber": the creator's ElevenLabs narration (voice.wav from voice.py),
real recorded effects and music from Mixkit (sfx/, see SOUNDS.md and fetch_sounds.py), and ambience for each place.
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
    """A recording from sfx/ as float samples at 44.1 kHz (mono, or 2 x n for stereo)."""
    key = (name, stereo)
    if key not in _cache:
        pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'sfx', name), '-ac', '2' if stereo else '1',
                              '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
        x = np.frombuffer(pcm, np.float32).astype(np.float64)
        _cache[key] = x.reshape(-1, 2).T.copy() if stereo else x
    return _cache[key]


def onset(x, frac=0.1):
    """Seconds until a recording first rises above `frac` of its peak level."""
    m = x if x.ndim == 1 else x.mean(axis=0)
    hop = SR // 100
    n = len(m) // hop
    rms = np.sqrt((m[: n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12)
    return float(np.argmax(rms > frac * rms.max())) / 100


def level(x):
    """RMS of the active part of a recording (frames above 10% of its peak)."""
    m = x if x.ndim == 1 else x.mean(axis=0)
    hop = SR // 100
    n = len(m) // hop
    rms = np.sqrt((m[: n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12)
    return float(np.sqrt(np.mean(rms[rms > 0.1 * rms.max()] ** 2)))


def cut(x, start=0.0, dur=None, fade_in=0.01, fade_out=0.04):
    """A piece of a recording with short fades so it starts and stops cleanly."""
    i0 = int(start * SR)
    i1 = len(x) if dur is None else min(len(x), i0 + int(dur * SR))
    y = x[i0:i1].copy()
    fi, fo = max(1, int(fade_in * SR)), max(1, int(fade_out * SR))
    y[:fi] *= np.linspace(0, 1, fi)
    y[-fo:] *= np.linspace(1, 0, fo)
    return y


def build(with_voice=True):
    DUR = END
    m = Mix(DUR)

    def fx(name, t, gain=1.0, pan=0.0, start=0.0, dur=None, align=True, bus='sfx'):
        """Places a recording so its onset lands on t (or its start, with align=False), at a gain relative to a
        common loudness for all effects."""
        x = load(name)
        piece = cut(x, start, dur)
        lead = onset(piece) if align else 0.0
        m.add(bus, piece * (0.1 / (level(x) + 1e-9)) * gain, t - lead, 1.0, pan)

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

    def whoosh(cut_t, gain=0.55, fast=False):
        """A whoosh whose peak lands just after the cut."""
        name = 'whoosh_fast.wav' if fast else 'whoosh_air.wav'
        x = load(name)
        peak = float(np.argmax(np.abs(x))) / SR
        m.add('sfx', x * (0.1 / (level(x) + 1e-9)) * gain, cut_t + 0.04 - peak, 1.0, 0.0)

    # ---- music: plays under the hook, stops dead on the record scratch, returns for the lab, drops out for the
    # sad trombone, and its real ending closes the video ----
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

    stop = T['dumber'] - 0.02
    music_seg(0.0, stop, 0.4, 0.02, 0.03)
    music_seg(START['lab'], T['maybe'] - 0.08, 0.4 + stop, 0.8, 0.12)
    tail = music.shape[1] / SR
    music_seg(START['cta'], DUR, tail - (DUR - START['cta']), 0.25, 0.3, gain=2.2)   # the ending is quieter in the track

    # ---- ambience ----
    amb('crickets.mp3', START['lab'] - 0.1, START['slides'] + 0.3, 0.65)
    amb('birds.wav', START['rested'] - 0.1, START['chart'] + 0.3, 1.5)
    amb('school_voices.mp3', START['exam'] - 0.1, DUR, 0.35, offset=20.0)
    amb('wall_clock.wav', START['exam'], START['twoshot'] + 0.2, 0.6, offset=2.0)

    # ---- 1: the hook: frantic pencil, then the record scratch ----
    t, k = 0.08, 0
    while t < T['dumber'] - 0.3:
        fx('pencil_scribble.wav' if k % 2 == 0 else 'pencil_fast.wav', t, 0.7 + 0.15 * (k % 3), -0.25, dur=0.55)
        t += 0.42 + 0.06 * (k % 2)
        k += 1
    fx('record_scratch.wav', T['dumber'] - 0.02, 1.7)
    # ---- 2: the clock spins to 3 a.m. ----
    whoosh(START['clock'], 0.5, fast=True)
    fx('clock_fast.wav', T['well'] - 0.05, 2.4, 0.15, dur=T['night1'] + 0.12 - T['well'] + 0.1)
    fx('clock_chime.wav', T['night1'] + 0.12, 0.8, 0.15, dur=START['lab'] - T['night1'] + 0.3)
    # ---- 3: the sleep lab: chalk, a point ----
    whoosh(START['lab'], 0.45)
    fx('chalk_writing.wav', T['harvard'] - 0.05, 1.0, -0.2, start=1.0, dur=0.55)
    fx('chalk_writing.wav', T['scientists'], 1.0, -0.1, start=3.2, dur=0.6)
    fx('pop_click.wav', T['kept'], 0.5, 0.5)
    fx('chalk_writing.wav', T['awake'], 1.0, 0.0, start=5.4, dur=0.55)
    # ---- 4: the slideshow ----
    whoosh(START['slides'], 0.45)
    fx('paper_slide.wav', START['slides'] + 0.12, 0.8, 0.0)
    t = T['learn']
    while t < T['pictures_e']:
        fx('camera_click.wav', t, 0.75, 0.2)
        t += 0.11
    # ---- 5: the rested group ----
    whoosh(START['rested'], 0.45)
    fx('sparkle.wav', T['another'] + 0.1, 0.7, 0.3)
    fx('bubble_pop.wav', T['sleep4'] - 0.08, 0.8, 0.0)
    # ---- 6-7: the chart ----
    whoosh(START['chart'], 0.45)
    fx('chalk_writing.wav', START['chart'] + 0.05, 1.0, 0.0, start=7.0, dur=0.5)
    fx('chalk_line.wav', T['later'] + 0.15, 0.9, -0.3)
    fx('chalk_writing.wav', T['even'], 1.0, -0.3, start=9.0, dur=0.6)
    fx('chalk_writing.wav', T['nighter6'] - 0.1, 1.0, 0.2, start=10.5, dur=0.55)
    fx('drum_impact.wav', T['nineteen'], 1.1, 0.0, dur=1.3)
    fx('chalk_line.wav', T['nineteen'] + 0.1, 0.8, 0.4)
    fx('pop_click.wav', T['less6'], 0.7, 0.5)
    fx('falling_whistle.wav', T['forty'] - 0.05, 1.3, 0.2)
    # ---- 8: brain scans ----
    whoosh(START['scan'], 0.45)
    fx('scanner_beeps.wav', START['scan'] + 0.1, 0.5, 0.0, dur=T['hippocampus'] - START['scan'])
    fx('sparkle.wav', T['hippocampus'], 0.8, 0.2)
    fx('sparkle_whoosh.wav', T['saves'], 0.7, 0.4, dur=1.3)
    fx('device_fail.wav', T['lit'], 0.7, 0.0)
    # ---- 9: the laptop dozes off ----
    whoosh(START['laptop'], 0.45)
    fx('typing.wav', START['laptop'] + 0.05, 1.0, 0.1, start=0.2, dur=T['half'] - START['laptop'] - 0.2)
    fx('buzzer.wav', T['half'], 0.6, 0.0, dur=0.8)
    fx('snore.wav', T['half'] + 0.4, 1.2, 0.0, start=0.6, dur=START['exam'] - T['half'] - 0.3)
    # ---- 10: the exam ----
    whoosh(START['exam'], 0.45)
    fx('pen_click.wav', T['test'] + 0.1, 1.6, -0.3)
    for k, tf in enumerate((T['harder'] + 0.08, T['anything'] + 0.02, T['stick'] - 0.04)):
        fx('paper_slide.wav', tf, 0.8, -0.3)
    fx('falling_whistle.wav', T['stick'] + 0.02, 0.8, -0.3)
    # ---- 11: the friend sleeps, then passes ----
    whoosh(START['friend'], 0.4)
    fx('snore.wav', START['friend'] + 0.15, 1.3, 0.4, start=0.6, dur=T['still'] - START['friend'] - 0.4)
    fx('bubble_pop.wav', T['sleeps'] - 0.08, 0.8, 0.0)
    fx('coin.wav', T['still'], 0.8, 0.3)
    fx('sparkle.wav', T['passes11'], 0.7, 0.3)
    # ---- 12: "maybe they're onto something", then the sad trombone's last two notes in the beat after it ----
    fx('sad_trombone.wav', T['something_e'] + 0.08, 1.6, -0.2, start=2.06, dur=2.1, align=False)
    # ---- 13: call to action ----
    whoosh(START['cta'], 0.4, fast=True)
    fx('bubble_pop.wav', T['tag'] - 0.05, 0.9, 0.0)
    fx('bubble_pop.wav', T['tag'] + 0.12, 0.7, -0.4)
    fx('sparkle.wav', T['tag'] + 0.4, 0.6, 0.4)

    # ---- voice, ducking, mix ----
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
    # Soft-knee limiter: the voice passes untouched, effect peaks are rounded off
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
