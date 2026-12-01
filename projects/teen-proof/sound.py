"""Soundtrack for "Two high school girls proved the impossible": the creator's ElevenLabs narration (voice.wav from
voice.py), Zaxschool's "Kidding Around" and real recorded effects from Mixkit (see SOUNDS.md and fetch_sounds.py).
Chatter in the classroom, a stamp for IMPOSSIBLE and a coin for the $500, pops for the labels and the question marks,
crickets and a ticking clock for the months of work at night (a crumple and a toss into the bin for every ball of
paper, a page turn for every month on the calendar), a fanfare when the proof works, a gasp at "Are you joking?",
camera shutters and an ovation at the conference, jingling keys and cheering at city hall, a ticking counter up to
ten proofs, and the music's own ending under the call to action. Every effect is lined up by its own onset (or its
peak), so hits land on the words; all times come from cues.py and shots.py, the same timing edit.py animates to.

Usage: python sound.py out.wav [--no-voice]
"""
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
sys.path.insert(0, HERE)   # first, so this project's shots.py wins over tools/shots.py
from cues import END, START, T  # noqa: E402
from shots import FLIGHT, THROWS  # noqa: E402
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
        """Places a recording so its onset (or its loudest moment, with peak=True) lands on t (or its start, with
        align=False), at a gain relative to a common loudness for all effects."""
        x = load(name)
        piece = cut(x, start, dur, fade_in=fade_in, fade_out=fade_out)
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

    # ---- music: "Kidding Around" under the story, its own ending under the call to action ----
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

    music_seg(0.0, START['cta'], 0.4, 0.4, 0.2)
    music_seg(START['cta'], DUR, total - (DUR - START['cta']) - 0.8, 0.25, 0.3, gain=2.2)   # skips the track's silent last second

    # ---- ambience: the classroom; the bedroom at night; the hall; city hall ----
    amb('school_voices.mp3', 0.0, START['theorem'] + 0.1, 0.35, offset=3.0, fade=0.3)
    amb('school_voices.mp3', START['didnt'] - 0.05, START['months'] + 0.1, 0.3, offset=20.0, fade=0.2)
    amb('crickets.mp3', START['months'] - 0.05, START['teacher'] + 0.1, 0.35, fade=0.3)
    amb('school_voices.mp3', START['teacher'] - 0.05, START['blewup'] + 0.1, 0.3, offset=30.0, fade=0.3)
    amb('school_voices.mp3', START['journal'] - 0.05, DUR, 0.3, offset=45.0, fade=0.3)

    # ---- 0: the hook: two girls, IMPOSSIBLE, $500 ----
    fx('pop_click.wav', T['girls0'] - 0.12, 0.6, -0.3)
    fx('pop_click.wav', T['girls0'] + 0.03, 0.6, 0.3)
    fx('stamp.wav', T['impossible0'] + 0.04, 1.1, 0.0)
    fx('drum_impact.wav', T['impossible0'] + 0.04, 0.35, 0.0, dur=0.9, fade_out=0.4)
    fx('coin.wav', T['n500'] - 0.04, 0.8, 0.1)
    fx('sparkle.wav', T['n500'] + 0.1, 0.45, 0.0)
    # ---- 1: the contest in New Orleans, the bonus question ----
    whoosh(START['contest'], 0.3)
    fx('pop_click.wav', T['y2022'] - 0.08, 0.6, 0.0)
    fx('bubble_pop.wav', T['bonus'] - 0.02, 0.6, -0.3)
    fx('bubble_pop.wav', T['bonus'] + 0.1, 0.55, 0.3)
    # ---- 2: the Pythagorean theorem, the giant diagram ----
    whoosh(START['theorem'], 0.4)
    fx('pop_click.wav', T['pythagorean'] - 0.1, 0.6, 0.0)
    for i, pan in enumerate((-0.4, 0.0, 0.4)):
        fx('bubble_pop.wav', T['pythagorean'] + 0.1 * i, 0.4, pan)
    fx('pop_click.wav', T['n2000'] - 0.1, 0.55, 0.0)
    # ---- 3: trigonometry was thought impossible (the book from 1927), because it is built on the rule ----
    whoosh(START['impossible'], 0.3)
    fx('stamp.wav', T['impossible3'] + 0.02, 1.1, 0.1)
    fx('drum_impact.wav', T['impossible3'] + 0.02, 0.35, 0.1, dur=0.9, fade_out=0.4)
    whoosh(22.95, 0.25)
    whoosh(T['trig3b'] - 0.15, 0.35)
    fx('bubble_pop.wav', T['trig3b'] - 0.1, 0.5, 0.0)
    # ---- 4: they didn't know that ----
    whoosh(START['didnt'], 0.3)
    fx('bubble_pop.wav', T['know'] - 0.1, 0.6, -0.3)
    fx('bubble_pop.wav', T['know'] + 0.02, 0.55, 0.3)
    # ---- 5: months of work at night: crumple, toss, the bin fills; the calendar turns ----
    whoosh(START['months'], 0.3)
    fx('clock_fast.wav', START['months'] + 0.2, 0.35, -0.3, dur=T['paper'] - START['months'], align=False, fade_in=0.2, fade_out=0.4)
    fx('pencil_scribble.wav', START['months'] + 0.1, 0.3, -0.1)
    for k, r in enumerate(THROWS):
        fx('paper_crumple.wav' if k % 2 else 'crumple_long.wav', r - 0.3, 0.32 + 0.04 * (k % 3), -0.05, start=0.0 if k % 2 else 0.9,
           dur=0.3, fade_out=0.08)
        fx('paper_trash.wav', r + FLIGHT - 0.02, 0.45 + 0.05 * (k % 2), 0.35)
    span = T['paper'] - START['months'] - 0.2
    for mi in range(1, 4):
        fx('page_turn.wav', START['months'] + 0.2 + mi * span / 4 - 0.05, 0.4, 0.4)
    # ---- 6: and they did it ----
    whoosh(START['didit'] + 0.1, 0.4)
    fx('paper_slide.wav', START['didit'] + 0.1, 0.45, 0.0)
    fx('fanfare.wav', T['did6'] - 0.02, 0.5, 0.0, dur=2.6, fade_out=0.8)
    fx('sparkle.wav', T['did6'] + 0.05, 0.6, 0.0)
    fx('cheer.wav', T['trig6'] + 0.2, 0.25, 0.0, dur=1.3, fade_out=0.6)
    # ---- 7: the teacher; "Are you joking?" ----
    whoosh(START['teacher'], 0.3)
    fx('bubble_pop.wav', T['present'] - 0.25, 0.7, 0.3)
    fx('gasp.wav', T['asked'] - 0.05, 0.4, 0.0)
    fx('bubble_pop.wav', T['asked'] + 0.3, 0.7, -0.1)
    # ---- 8: it blew up: shutters and an ovation; the keys to the city; a shoutout ----
    whoosh(START['blewup'], 0.4, fast=True)
    fx('drum_impact.wav', T['blew'] - 0.03, 0.5, 0.0, dur=1.2, fade_out=0.5)
    fx('press.wav', T['blew'] - 0.1, 0.5, 0.0, start=1.3, dur=START['keys'] - T['blew'] + 0.3, align=False, fade_in=0.02, fade_out=0.3)
    fx('ovation.wav', T['blew'] - 0.1, 0.45, 0.0, dur=START['keys'] - T['blew'] + 1.2, align=False, fade_in=0.15, fade_out=0.9)
    whoosh(START['keys'], 0.3)
    fx('keys.wav', T['keys'] - 0.05, 0.9, -0.2)
    fx('cheer.wav', T['keys'] + 0.1, 0.4, 0.0, dur=3.0, fade_out=1.0)
    fx('drum_impact.wav', T['shoutout'] - 0.05, 0.4, 0.0, dur=0.9, fade_out=0.4)
    fx('bubble_pop.wav', T['shoutout'] - 0.08, 0.7, 0.0)
    fx('sparkle.wav', T['shoutout'] + 0.05, 0.5, 0.0)
    # ---- 9: the journal, ten proofs ----
    whoosh(START['journal'], 0.3)
    fx('page_turn.wav', T['published'] - 0.1, 0.5, 0.1)
    for i in range(9):   # the counter ticking up to ten
        fx('pop_click.wav', T['ten'] - 0.1 + 0.6 * i / 9, 0.32, 0.0)
    fx('bell_ding.wav', T['ten'] + 0.5, 0.7, 0.0)
    fx('sparkle.wav', T['ten'] + 0.55, 0.5, 0.0)
    # ---- 10: not going into math ----
    whoosh(START['notmath'], 0.3)
    fx('pop_click.wav', T['neither'] + 0.3, 0.6, -0.3)
    fx('pop_click.wav', T['neither'] + 0.5, 0.6, 0.3)
    fx('bubble_pop.wav', T['joked'], 0.7, 0.3)
    # ---- 11: call to action ----
    whoosh(START['cta'], 0.4, fast=True)
    fx('paper_slide.wav', START['cta'] + 0.2, 0.4, 0.2)
    fx('bubble_pop.wav', T['send'] - 0.05, 0.9, -0.2)
    fx('gasp.wav', T['bad'] - 0.12, 0.3, 0.0)

    # ---- voice, ducking, mix (as in projects/teen-tv/sound.py) ----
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
