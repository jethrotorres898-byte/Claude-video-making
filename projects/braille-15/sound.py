"""Soundtrack for "At 15, a blind kid invented a way to read with your fingers": the creator's ElevenLabs narration
(voice.wav from voice.py), Zaxschool's "Kidding Around" and real recorded effects from Mixkit (see SOUNDS.md).

The music plays under the start of the story and cuts dead on the white flash at "eye". The blindness plays over a
soft clarinet. The music comes back when Louis reaches Paris and goes again at "his own school didn't want it". One
church bell rings at "two years after he died", and the music returns for "Today", its own ending under the call to
action. There are children's voices at school and crickets for the nights of work. One pen click is a punched dot, a
ticking clock is "one page took forever", a buzzer is "way too complicated", a sparkle and a bell are the six dots,
and an elevator ding is the elevator buttons. Pops mark the labels and cards, whooshes the cuts. Every time comes
from cues.py, the same narration timings edit.py animates to.

Usage: python sound.py out.wav [--no-voice]"""
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
sys.path.insert(0, HERE)
from cues import END, cue, cue_end  # noqa: E402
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

    def fx(name, t, gain=1.0, pan=0.0, start=0.0, dur=None, align=True, fade_in=0.01, fade_out=0.04, peak=False):
        x = load(name)
        piece = cut(x, start, dur, fade_in=fade_in, fade_out=fade_out)
        lead = float(np.argmax(np.abs(piece))) / SR if peak else onset(piece) if align else 0.0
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

    def whoosh(at, gain=0.45, fast=False):
        x = load('whoosh_fast.wav' if fast else 'whoosh_air.wav')
        peak = float(np.argmax(np.abs(x))) / SR
        m.add('sfx', x * (0.1 / (level(x) + 1e-9)) * gain, at + 0.04 - peak, 1.0, 0.0)

    # ---- music ----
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

    eye = cue(2, 'eye')
    music_seg(0.0, eye + 0.02, 0.4, 0.3, 0.02)                                   # cut dead on the flash
    music_seg(cue(4) - 0.1, cue(12) + 0.4, 24.0, 0.6, 0.6)                       # Paris .. "didn't want it"
    music_seg(cue(13) - 0.2, cue(14), 60.0, 0.5, 0.2)                            # "Today"
    music_seg(cue(14), DUR, total - (DUR - cue(14)) - 0.8, 0.25, 0.3, gain=2.0)  # the track's own ending

    # ---- ambience ----
    amb('school_voices.mp3', 0.0, cue(1) + 0.1, 0.3, offset=3.0, fade=0.3)
    amb('school_voices.mp3', cue(4) + 0.3, cue(9) + 0.1, 0.22, offset=20.0, fade=0.6)
    amb('crickets.mp3', cue(9) - 0.05, cue(11) + 0.1, 0.4, fade=0.4)
    amb('school_voices.mp3', cue(11) - 0.05, cue(12, 'They'), 0.2, offset=40.0, fade=0.4)
    amb('school_voices.mp3', cue(13, 'even') - 0.1, DUR, 0.3, offset=50.0, fade=0.3)

    # ---- 0: the hook: a fingertip lands on the sign's dots and reads along them; cut to Jax, who gasps ----
    fx('pen_click.wav', 0.5, 0.3, 0.1)
    fx('paper_slide.wav', cue(0, 'read') - 0.15, 0.3, -0.1, fade_in=0.15, fade_out=0.3)
    whoosh(cue(0, 'using'), 0.35)
    fx('gasp.wav', cue(0, 'using') + 0.25, 0.3, 0.0)
    # ---- 1: the workshop, 1812 ----
    whoosh(cue(1))
    fx('pop_click.wav', cue(1, 'eighteen') - 0.05, 0.55, -0.2)
    fx('pop_click.wav', cue(1, 'Louis') - 0.05, 0.55, 0.2)
    # ---- 2: the awl; the flash on "eye" ----
    whoosh(cue(2), 0.35)
    fx('drum_impact.wav', eye + 0.02, 1.2, 0.0, dur=1.6, fade_out=0.8)
    # ---- 3: blind by five ----
    fx('clarinet_suspense.wav', cue(3) + 0.1, 0.45, 0.0, dur=min(6.0, cue(4) - cue(3)), fade_out=1.0)
    fx('pop_click.wav', cue(3, 'five') - 0.05, 0.4, 0.0)
    # ---- 4: Paris ----
    whoosh(cue(4), 0.5)
    fx('pop_click.wav', cue(4, 'Paris') - 0.45, 0.55, 0.0)
    # ---- 5: giant books, too heavy ----
    whoosh(cue(5), 0.35)
    fx('page_turn.wav', cue(5, 'books') - 0.1, 0.5, 0.0)
    whoosh(cue(5, 'so'), 0.35, fast=True)
    fx('stamp.wav', cue(5, 'heavy') + 0.05, 0.9, 0.0)
    fx('gasp.wav', cue(5, 'lift') - 0.05, 0.35, 0.0)
    # ---- 6: one page took forever ----
    fx('clock_fast.wav', cue(6), 0.55, 0.0, dur=max(0.5, cue_end(6) - cue(6) + 0.4), fade_out=0.3)
    # ---- 7, 8: the dot code; too complicated ----
    whoosh(cue(7), 0.4)
    fx('paper_slide.wav', cue(7, 'code') - 0.05, 0.6, 0.0)
    fx('bubble_pop.wav', cue(7, 'retired') - 0.1, 0.6, 0.3)
    fx('bubble_pop.wav', cue(8, 'way') - 0.1, 0.6, 0.0)
    fx('buzzer.wav', cue(8, 'complicated') + 0.05, 0.45, 0.0)
    # ---- 9, 10: nights with the awl ----
    whoosh(cue(9), 0.35)
    t, end = cue(9, 'he'), cue(10)
    while t < end:
        fx('pen_click.wav', t, 0.5, 0.15)
        t += 1 / 2.6
    fx('pop_click.wav', cue(9, 'three') - 0.05, 0.5, 0.0)
    fx('drum_impact.wav', cue(10) + 0.05, 0.6, 0.0, dur=1.2, fade_out=0.6)
    # ---- 11: six dots ----
    whoosh(cue(11), 0.4)
    fx('sparkle.wav', cue(11, 'six') - 0.05, 0.7, 0.0)
    fx('bell_ding.wav', cue(11, 'six') + 0.15, 0.45, 0.0)
    # ---- 12: didn't want it; 1854, two years after he died ----
    whoosh(cue(12, 'They'), 0.3)
    fx('pop_click.wav', cue(12, 'official') - 0.05, 0.45, 0.0)
    fx('church_bell.mp3', cue(12, 'two') - 0.1, 0.55, 0.0, dur=4.0, fade_out=1.5)
    # ---- 13: today, everywhere; even our school ----
    fx('sparkle_whoosh.wav', cue(13) - 0.05, 0.5, 0.0)
    fx('bell_ding.wav', cue(13, 'elevator') + 0.05, 0.6, -0.3)
    fx('bubble_pop.wav', cue(13, 'signs') - 0.05, 0.6, 0.3)
    fx('bubble_pop.wav', cue(13, 'medicine') - 0.05, 0.6, -0.1)
    whoosh(cue(13, 'even'), 0.4)
    # ---- 14: the call to action ----
    fx('pop_click.wav', cue(14, 'friend') - 0.05, 0.5, 0.0)

    # ---- voice, ducking, mix (as in projects/teen-proof/sound.py) ----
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
