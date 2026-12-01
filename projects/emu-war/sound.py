"""Soundtrack for "Australia went to war with emus... and lost": the creator's ElevenLabs narration (voice.wav from
voice.py), real recorded effects, outback ambience and Zaxfacts' jazz from Mixkit (sfx/, see SOUNDS.md and
fetch_sounds.py). Every effect is lined up by its own onset, so hits land on the words; all times come from cues.py,
the same timing edit.py animates to.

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

    # ---- music: the jazz runs under the story, stops so the sad trombone after "the army gave up" plays in
    # silence, comes back for round two, and the track's own ending closes the video ----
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

    stop = T['gave8'] - 0.12
    resume = START['round2'] + 0.05
    end_len = DUR - START['cta']
    end_off = 137.6 - end_len
    body = music[:, int(1.6 * SR):int((1.6 + stop) * SR)]
    tail = music[:, int(end_off * SR):int(137.6 * SR)]
    tail_gain = float(np.clip(np.sqrt(np.mean(body ** 2)) / (np.sqrt(np.mean(tail ** 2)) + 1e-9) * 1.15, 0.6, 2.8))
    music_seg(0.0, stop, 1.6, 0.02, 0.3)
    music_seg(resume, START['cta'], 1.6 + stop, 0.35, 0.25)
    music_seg(START['cta'], DUR, end_off, 0.2, 0.3, gain=tail_gain)

    # ---- ambience: the outback (wind and birds) under the farm and the bush ----
    amb('outback.mp3', 0.0, START['army'] + 0.1, 0.55)
    amb('outback.mp3', START['scatter'] - 0.05, START['cta'] + 0.1, 0.5, offset=20.0)

    # ---- 1: the gun, the emu, "the emus won" ----
    whoosh(T['emus0'] - 0.1, 0.5, fast=True)
    fx('bubble_pop.wav', T['emus0'] - 0.02, 0.9, 0.3)
    fx('party_trumpet.wav', T['won'] - 0.02, 1.2, 0.2)
    fx('sparkle.wav', T['won'] + 0.08, 0.6, -0.2)
    # ---- 2: the veterans' farms ----
    whoosh(START['farm'], 0.35)
    fx('bubble_pop.wav', T['world1'] - 0.08, 0.7, 0.0)
    fx('pop_click.wav', T['veterans'] - 0.1, 0.7, 0.2)
    fx('sparkle.wav', T['wheat'] - 0.05, 0.8, 0.3)
    # ---- 3: twenty thousand emus; munching; the fence goes down ----
    whoosh(START['invade'], 0.35)
    fx('stampede.wav', T['twenty'] - 0.5, 0.8, 0.0, dur=3.0, fade_out=0.7)
    fx('bubble_pop.wav', T['twenty'] - 0.07, 0.8, 0.0)
    fx('munch.wav', T['ate'] - 0.05, 1.3, -0.2)
    fx('munch.wav', T['crops'] + 0.25, 1.1, 0.3)
    whoosh(T['wrecked'] - 0.25, 0.6, fast=True)
    fx('snap.wav', T['wrecked'] + 0.08, 1.4, -0.2)
    fx('drum_impact.wav', T['wrecked'] + 0.1, 0.6, 0.0, dur=0.9, fade_out=0.3)
    # ---- 4: the farmers want machine guns ----
    whoosh(START['ask'], 0.35)
    fx('pop_click.wav', T['exsoldiers'] - 0.08, 0.8, 0.0)
    whoosh(T['asked'] - 0.05, 0.5, fast=True)
    fx('stamp.wav', T['machine3'], 1.2, 0.1)
    # ---- 5: the army arrives, item by item ----
    fx('fanfare.wav', START['army'] + 0.02, 0.9, 0.0, dur=5.6, fade_out=0.8)
    fx('bubble_pop.wav', T['major4'] - 0.06, 0.7, 0.0)
    for tk, pan in ((T['major4'] + 0.02, 0.0), (T['two4'] + 0.05, -0.4), (T['soldiers4'] + 0.1, 0.4)):
        fx('drum_impact.wav', tk, 0.75, pan, dur=0.7, fade_out=0.25)
    whoosh(T['two4b'] - 0.12, 0.55, fast=True)
    whoosh(T['machine4'] - 0.12, 0.55, fast=True)
    fx('drum_impact.wav', T['ten'] + 0.02, 1.3, 0.0, dur=1.2, fade_out=0.4)
    # ---- 6: the flock splits up ----
    fx('record_scratch.wav', START['scatter'] + 0.04, 0.7, 0.0, dur=0.6)
    fx('stampede.wav', T['split'] - 0.1, 1.1, 0.0, start=2.0, dur=2.6, fade_out=0.6)
    whoosh(T['split'], 0.5, fast=True)
    whoosh(T['groups'], 0.45, fast=True)
    # ---- 7: the ambush at the dam: the gun jams ----
    whoosh(START['dam'], 0.35)
    fx('bubble_pop.wav', T['ambush'] - 0.05, 0.6, -0.3)
    fx('jam_click.mp3', T['jammed'] - 0.02, 1.5, 0.0)
    fx('jam_click.mp3', T['jammed'] + 0.28, 1.2, 0.0)
    fx('stampede.wav', T['twelve'] - 0.1, 0.8, 0.4, start=5.0, dur=1.6, fade_out=0.5)
    whoosh(T['twelve'], 0.4, fast=True)
    # ---- 8: the truck can't keep up ----
    fx('truck.wav', START['truck'] - 0.05, 1.1, -0.2, dur=START['retreat'] - START['truck'] + 0.15, fade_out=0.5, align=False)
    whoosh(START['truck'] + 0.25, 0.55, fast=True)
    fx('stampede.wav', START['truck'] + 0.1, 0.5, 0.4, start=7.0, dur=3.0, fade_out=0.6)
    # ---- 9: a week later, they give up ----
    whoosh(START['retreat'], 0.3)
    fx('bubble_pop.wav', START['retreat'] + 0.05, 0.6, 0.0)
    fx('sad_trombone.wav', T['gave8'] - 0.05, 1.2, 0.0, dur=2.8, fade_out=0.8)
    # ---- 10: round two, called off ----
    fx('march.wav', START['round2'] + 0.05, 0.9, 0.0, dur=T['called'] - START['round2'] - 0.05, fade_out=0.15, align=False)
    fx('bell_ding.wav', T['round'] - 0.05, 1.2, 0.0)
    fx('bell_ding.wav', T['two9'] + 0.12, 1.1, 0.0)
    fx('stamp.wav', T['called'] - 0.02, 1.7, 0.0)
    fx('drum_impact.wav', T['called'], 0.8, 0.0, dur=0.9, fade_out=0.3)
    fx('drum_joke.wav', T['again'] + 0.3, 1.0, 0.0)
    # ---- 11: the major's verdict; the emu squad ----
    whoosh(START['quote'], 0.35)
    fx('paper_slide.wav', T['said'] - 0.12, 0.9, 0.0)
    fx('march.wav', START['quote'] + 0.3, 0.45, 0.2, start=1.0, dur=START['cta'] - START['quote'] - 0.6, fade_out=0.6, align=False)
    fx('sparkle.wav', T['bullets10'] - 0.1, 0.7, -0.3)
    fx('sparkle.wav', T['world10'] - 0.08, 0.9, 0.3)
    # ---- 12: call to action ----
    whoosh(START['cta'], 0.45, fast=True)
    fx('bubble_pop.wav', T['tag'] - 0.05, 0.9, 0.0)
    fx('bubble_pop.wav', T['tag'] + 0.12, 0.7, -0.4)
    fx('sparkle.wav', T['emu'] - 0.05, 0.7, 0.3)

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
