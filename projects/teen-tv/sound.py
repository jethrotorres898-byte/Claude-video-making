"""Soundtrack for "A 14-year-old invented electronic TV while plowing a field": the creator's ElevenLabs narration
(voice.wav from voice.py), Zaxschool's "Kidding Around" and real recorded effects from Mixkit (see SOUNDS.md and
fetch_sounds.py). The farm and the horse's hooves run under the field, a bell dings on the idea, static hisses while the
picture is sent line by line, chalk scratches the diagram on the board, the first TV crackles before its straight line,
a coin rings for the dollar sign, the music stops dead with a record scratch on "He said no." and comes back for the
court, daylight bursts through the doors for the teacher, and a gavel, a stamp and a fanfare land on "Philo won."
Every effect is lined up by its own onset (or its peak), so hits land on the words; all times come from cues.py, the
same timing edit.py animates to.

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

    def gavel(at, gain=1.0):
        """One bang of the gavel: the first knock of the recording, with a soft drum underneath for weight."""
        fx('knock.wav', at, gain, 0.0, dur=0.17, fade_out=0.05)
        fx('drum_impact.wav', at, 0.3 * gain, 0.0, dur=0.6, fade_out=0.3)

    # ---- music: "Kidding Around" under the story, stopped dead by "He said no.", back for the court, its own ending
    # under the call to action ----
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

    stop = T['no'] - 0.06
    music_seg(0.0, stop, 0.4, 0.4, 0.06)
    music_seg(START['court'] + 0.1, START['cta'], 0.4 + stop, 0.5, 0.2)
    music_seg(START['cta'], DUR, total - (DUR - START['cta']) - 0.8, 0.25, 0.3, gain=2.2)   # skips the track's silent last second

    # ---- ambience: the farm and the horse's hooves; the classroom ----
    amb('farm.wav', 0.0, START['idea'] + 0.15, 0.75, fade=0.2)
    amb('horse_walk.wav', 0.0, START['rows'] + 0.1, 0.45, fade=0.2)
    amb('horse_walk.wav', START['rows'] + 0.1, START['idea'] + 0.1, 0.25, offset=6.0, fade=0.3)
    amb('school_voices.mp3', START['board'] - 0.05, START['built'] + 0.1, 0.35, offset=10.0, fade=0.3)
    amb('school_voices.mp3', START['cta'] - 0.05, DUR, 0.35, offset=40.0, fade=0.3)

    # ---- 0: the hook: 14 years old, the idea ----
    fx('pop_click.wav', T['fourteen'] - 0.02, 0.7, 0.0)
    fx('bubble_pop.wav', T['electronic'] - 0.2, 0.7, 0.3)
    fx('bell_ding.wav', T['electronic'] - 0.05, 0.8, 0.3)
    fx('sparkle.wav', T['electronic'] + 0.05, 0.5, 0.3)
    fx('horse_snort.wav', T['field'] + 0.25, 0.5, -0.3)
    # ---- 1: Idaho, 1921, Philo Farnsworth ----
    whoosh(START['field'], 0.3)
    fx('pop_click.wav', T['y1921'] - 0.08, 0.6, 0.2)
    fx('pop_click.wav', T['philo1'] - 0.08, 0.6, 0.2)
    # ---- the rows from above, lighting up like a TV's lines ----
    whoosh(START['rows'], 0.35)
    fx('sparkle.wav', T['row1b_e'] - 0.3, 0.55, 0.0)
    # ---- 2: a picture sent line by line, with electricity ----
    whoosh(START['idea'], 0.3)
    fx('static.wav', T['picture'], 0.22, 0.0, start=1.0, dur=T['line2b'] + 0.4 - T['picture'], align=False, fade_in=0.2, fade_out=0.3)
    fx('pop_click.wav', T['line2'] - 0.08, 0.6, -0.2)
    fx('power_up.wav', T['electricity'] - 0.1, 0.7, 0.0, dur=1.3, fade_out=0.5)
    # ---- 3: the blackboard ----
    whoosh(START['board'], 0.3)
    fx('pop_click.wav', START['board'] + 0.06, 0.6, 0.0)
    fx('chalk_writing.wav', T['drew'] - 0.1, 0.6, -0.2, start=0.5, dur=T['teacher3'] - T['drew'] + 0.1, align=False, fade_in=0.05,
       fade_out=0.15)
    fx('sparkle.wav', T['teacher3'] - 0.15, 0.6, 0.3)
    # ---- 4: 1927: the first picture: static, a straight line, a dollar sign; the investors ----
    whoosh(START['built'], 0.3)
    fx('pop_click.wav', T['six'] - 0.03, 0.6, 0.0)
    fx('power_up.wav', T['built'] - 0.1, 0.6, -0.2, dur=1.2, fade_out=0.5)
    fx('static.wav', T['first4'] - 0.1, 0.4, -0.2, start=3.0, dur=T['straight'] - T['first4'] - 0.05, align=False, fade_in=0.05,
       fade_out=0.06)
    fx('bell_ding.wav', T['straight'] - 0.15, 0.6, -0.2)
    fx('coin.wav', T['then4'] + 0.6, 0.8, -0.2)
    fx('bubble_pop.wav', T['investors'] - 0.3, 0.6, -0.4)
    fx('bubble_pop.wav', T['investors'] - 0.18, 0.6, 0.4)
    fx('sparkle.wav', T['investors'], 0.5, 0.0)
    # ---- 5: RCA offers $100,000; "No." ----
    whoosh(START['rca'], 0.3)
    fx('drum_impact.wav', T['giant'] - 0.05, 0.6, 0.0, dur=1.4, fade_out=0.5)
    whoosh(T['offered'] - 0.3, 0.3)
    fx('money_bag.wav', T['offered'] - 0.05, 0.7, 0.0)
    fx('coin.wav', T['money'] - 0.05, 0.7, 0.1)
    fx('record_scratch.wav', T['no'] - 0.08, 0.9, 0.0)
    fx('bubble_pop.wav', T['no'] - 0.1, 0.6, 0.2)
    # ---- 6: court: "WE INVENTED IT FIRST!" ----
    gavel(T['court'] + 0.05)
    fx('bubble_pop.wav', T['claiming'] - 0.1, 0.7, -0.3)
    # ---- 7: the doors burst open: the teacher, the sketch from 1922 ----
    whoosh(T['but7'], 0.6)
    fx('drum_impact.wav', T['but7'] - 0.05, 0.45, -0.3, dur=1.0, fade_out=0.4)
    fx('sparkle.wav', T['but7'] + 0.05, 0.6, -0.3)
    whoosh(T['but7'] + 0.15, 0.35, fast=True)
    fx('paper_slide.wav', T['rescue'] - 0.15, 0.6, 0.0)
    whoosh(T['sketch'] - 0.15, 0.3)
    fx('sparkle.wav', T['y1922'] - 0.05, 0.5, 0.2)
    # ---- 8: Philo won; RCA has to pay ----
    gavel(T['won'])
    fx('stamp.wav', T['won'], 1.2, 0.0)
    fx('fanfare.wav', T['won'] + 0.12, 0.45, 0.0, dur=2.0, fade_out=0.6)
    fx('coin.wav', T['rca8'] - 0.05, 0.45, 0.3)
    fx('coin.wav', T['rca8'] + 0.5, 0.4, -0.3)
    fx('money_bag.wav', T['pay'] - 0.05, 0.5, 0.2)
    fx('sad_trombone.wav', T['pay'] + 0.1, 0.35, -0.2, dur=1.9, fade_out=0.5)
    # ---- 9: call to action ----
    whoosh(START['cta'], 0.4, fast=True)
    fx('bubble_pop.wav', T['send'] - 0.05, 0.9, -0.2)
    fx('chalk_line.wav', T['drawing9'] - 0.05, 0.3, 0.2)

    # ---- voice, ducking, mix (as in projects/cottingley/sound.py) ----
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
