"""Soundtrack for "Two girls fooled Sherlock Holmes's creator with paper fairies": the creator's ElevenLabs narration
(voice.wav from voice.py), Zaxfacts' jazz and real recorded effects from Mixkit (see SOUNDS.md and fetch_sounds.py).
The beck babbles while Frances splashes, a harp sweeps up as the fairies appear in the developing tray, a clock ticks
faster and faster through sixty years, a record scratches on "drawings", a stamp lands on FAKE, and the jazz stops for
the mystery of the fifth photo before its own ending plays under the call to action. Every effect is lined up by its
own onset (or its peak), so hits land on the words; all times come from cues.py, the same timing edit.py animates to.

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

    def fx(name, t, gain=1.0, pan=0.0, start=0.0, dur=None, align=True, fade_out=0.04, peak=False):
        """Places a recording so its onset (or its loudest moment, with peak=True) lands on t (or its start, with
        align=False), at a gain relative to a common loudness for all effects."""
        x = load(name)
        piece = cut(x, start, dur, fade_out=fade_out)
        lead = float(np.argmax(np.abs(piece))) / SR if peak else onset(piece) if align else 0.0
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

    # ---- music: Zaxfacts' jazz under the story, gone for the fifth photo, its own ending under the call to action ----
    music = load('music.mp3', stereo=True)
    mb = m.bus('music')
    total = music.shape[1] / SR

    def music_seg(t0, t1, offset, fade_in=0.02, fade_out=0.05, gain=1.0):
        n = int((t1 - t0) * SR)
        seg = music[:, int(offset * SR):int(offset * SR) + n] * gain
        n = seg.shape[1]
        fi, fo = max(1, int(fade_in * SR)), max(1, int(fade_out * SR))
        seg[:, :fi] *= np.linspace(0, 1, fi)
        seg[:, -fo:] *= np.linspace(1, 0, fo)
        i = int(t0 * SR)
        mb[:, i:i + n] += seg[:, :m.n - i]

    stop = START['fifth'] + 0.4
    end_len = DUR - START['cta']
    end_off = total - 3.0 - end_len
    body = music[:, int(1.6 * SR):int((1.6 + stop) * SR)]
    tail = music[:, int(end_off * SR):int((total - 3.0) * SR)]
    tail_gain = float(np.clip(np.sqrt(np.mean(body ** 2)) / (np.sqrt(np.mean(tail ** 2)) + 1e-9) * 1.1, 0.6, 2.8))
    music_seg(0.0, stop, 1.6, 0.4, 1.0)
    music_seg(START['cta'], DUR, end_off, 0.3, 0.3, gain=tail_gain)

    # ---- ambience: the beck ----
    amb('beck.wav', START['beck'] - 0.05, START['home'] + 0.15, 0.8)
    amb('beck.wav', START['photo'], START['dad'] + 0.1, 0.35, offset=20.0)

    # ---- 0: the photo, Doyle, the paper fairy ----
    fx('paper_slide.wav', 0.05, 0.7, 0.0)
    fx('bubble_pop.wav', T['man'] - 0.12, 0.6, 0.3)
    fx('pop_click.wav', T['sherlock'] - 0.1, 0.8, 0.0)
    fx('fairy_glitter.wav', T['fairies0'] - 0.1, 0.7, -0.2)
    fx('paper_slide.wav', T['paper'] - 0.1, 0.8, 0.0)
    fx('record_scratch.wav', T['paper'] + 0.02, 0.9, 0.0)
    # ---- 1: splashing in the beck, soaked ----
    whoosh(START['beck'], 0.35)
    fx('pop_click.wav', T['y1917'] - 0.1, 0.6, 0.0)
    k = 0
    while START['beck'] + (0.25 + k) / 1.6 < T['soaked'] - 0.4:
        fx('splash.wav', START['beck'] + (0.25 + k) / 1.6, 0.35, (-0.2, 0.2)[k % 2])
        k += 1
    fx('drip.wav', T['soaked'], 0.6, 0.1, start=0.8, dur=4.6, fade_out=0.4)
    # ---- 2: home, dripping: "FAIRIES!" ----
    whoosh(START['home'], 0.3)
    fx('drip.wav', START['home'] + 0.1, 0.45, -0.2, start=2.0, dur=3.0, fade_out=0.4)
    fx('bubble_pop.wav', T['excuse'] - 0.07, 0.7, 0.3)
    fx('bubble_pop.wav', T['fairies1'] - 0.28, 0.8, -0.3)
    fx('fairy_glow.wav', T['fairies1'] - 0.2, 0.6, -0.2)
    # ---- 3: dad's camera; Elsie winks ----
    whoosh(START['camera'], 0.3)
    fx('sparkle.wav', T['borrowed'], 0.6, 0.2)
    fx('pop_click.wav', T['dads'] - 0.1, 0.6, 0.3)
    fx('giggle.wav', T['prove'] + 0.1, 0.55, 0.2)
    # ---- 4: the darkroom: the fairies come up in the tray ----
    whoosh(START['darkroom'], 0.3)
    fx('door_creak.wav', START['darkroom'] + 0.1, 0.45, -0.5)
    fx('pour.wav', START['darkroom'] + 0.2, 0.35, 0.1, start=10.0, dur=3.0, fade_out=0.6)
    fx('harp.wav', T['there3'] + 0.05, 0.8, 0.0, peak=True)
    fx('gasp.wav', T['there3'] + 0.05, 0.6, 0.0)
    # ---- 5: the photo ----
    fx('camera.wav', START['photo'] + 0.02, 0.8, 0.0)
    fx('fairy_glitter.wav', T['dancing'] - 0.1, 0.6, 0.2)
    # ---- 6: dad is stumped ----
    whoosh(START['dad'], 0.3)
    fx('clarinet_suspense.wav', START['dad'] + 0.2, 0.5, 0.0)
    for tq in (T['but4'], T['how']):
        fx('bubble_pop.wav', tq - 0.1, 0.6, 0.2)
    # ---- 7: the photos reach Arthur Conan Doyle; he believes ----
    whoosh(START['doyle'], 0.3)
    whoosh(START['doyle'] + 0.7, 0.45, fast=True)
    fx('paper_slide.wav', T['reached'] - 0.18, 0.7, 0.0)
    fx('pop_click.wav', T['arthur'] - 0.1, 0.6, 0.0)
    fx('sparkle.wav', T['believed'] - 0.05, 0.8, 0.2)
    fx('fairy_glow.wav', T['believed'], 0.5, -0.2)
    # ---- 8: the magazine ----
    fx('magazine.wav', START['magazine'] + 0.05, 0.6, 0.0, start=0.8, dur=1.6, fade_out=0.4)
    whoosh(START['magazine'] + 0.2, 0.4, fast=True)
    fx('paper_slide.wav', T['evidence'] - 0.1, 0.6, 0.3)
    fx('bubble_pop.wav', T['real6'] - 0.07, 0.8, -0.3)
    # ---- 9: sixty years go by; they confess ----
    whoosh(START['secret'], 0.3)
    fx('bubble_pop.wav', START['secret'] + 0.08, 0.6, -0.3)
    clock = load('clock.wav')
    tick = cut(clock, 0.22, 0.24, fade_out=0.08)
    tt = T['sixty'] - 0.25
    gap = 0.3
    while tt < T['y1983']:   # ticking faster and faster
        m.add('sfx', tick * (0.1 / (level(tick) + 1e-9)) * 0.55, tt - onset(tick), 1.0, 0.0)
        tt += gap
        gap = max(0.07, gap * 0.82)
    fx('drum_impact.wav', T['y1983'] + 0.02, 0.6, 0.0, dur=1.0, fade_out=0.3)
    fx('drum_impact.wav', T['confessed'], 0.7, 0.0, dur=1.2, fade_out=0.4)
    # ---- 10: the truth: copied, cut out, pinned up ----
    fx('page_turn.wav', START['reveal'] + 0.06, 0.8, 0.0)
    fx('record_scratch.wav', T['drawings'], 0.9, 0.0)
    whoosh(T['copied'], 0.35, fast=True)
    fx('pop_click.wav', T['copied'] + 0.05, 0.6, -0.3)
    fx('scissors.wav', T['cut'] - 0.05, 0.9, 0.2)
    fx('pop_click.wav', T['held'], 0.7, 0.0)
    fx('stamp.wav', T['hatpins_e'] - 0.05, 1.4, 0.0)
    # ---- 11: the fifth photo ----
    fx('mystery.wav', START['fifth'] + 0.05, 0.7, 0.0)
    fx('bubble_pop.wav', T['swore'] - 0.1, 0.6, 0.3)
    fx('fairy_glow.wav', T['until'], 0.45, 0.0)
    # ---- 12: call to action ----
    whoosh(START['cta'], 0.4, fast=True)
    fx('bubble_pop.wav', T['send'] - 0.05, 0.9, -0.2)
    fx('sparkle.wav', T['believes'], 0.6, 0.3)

    # ---- voice, ducking, mix (as in projects/mincemeat/sound.py) ----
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
