"""Soundtrack for "The man who sold the Eiffel Tower": the creator's ElevenLabs narration (voice.wav from voice.py),
real recorded effects and music from Mixkit (sfx/, see SOUNDS.md and fetch_sounds.py), and ambience for each place.
Every effect is lined up by its own onset, so hits land on the words; all times come from cues.py, the same timing
edit.py animates to. The jazz drops out for the punchline and its real ending closes the video.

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
STAMP_TIMES = (T['faked'] + 0.05, T['letters'] - 0.33, T['letters'] + 0.08)   # as in edit.py
LANDING = T['seven'] + 0.2                                                    # the weight hits the floor


def load(name, stereo=False):
    """A recording from sfx/ as float samples at 44.1 kHz (mono, or 2 x n for stereo)."""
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
    """Seconds until a recording first rises above `frac` of its peak level."""
    rms = _rms_frames(x)
    return float(np.argmax(rms > frac * rms.max())) / 100


def level(x):
    """RMS of the active part of a recording (frames above 10% of its peak)."""
    rms = _rms_frames(x)
    return float(np.sqrt(np.mean(rms[rms > 0.1 * rms.max()] ** 2)))


def cut(x, start=0.0, dur=None, fade_in=0.01, fade_out=0.04):
    """A piece of a recording with short fades so it starts and stops cleanly."""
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

    # ---- music: the jazz runs under the whole story, stops before "apprentice salesman" so the punchline and the
    # rimshot land in silence, and the track's own ending closes the video ----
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

    stop = T['job'] + 0.35
    end_len = DUR - START['cta']
    end_off = 137.6 - end_len
    body = music[:, int(1.6 * SR):int((1.6 + stop) * SR)]
    tail = music[:, int(end_off * SR):int(137.6 * SR)]
    tail_gain = float(np.clip(np.sqrt(np.mean(body ** 2)) / (np.sqrt(np.mean(tail ** 2)) + 1e-9) * 1.15, 0.6, 2.8))
    music_seg(0.0, stop, 1.6, 0.02, 0.3)
    music_seg(START['cta'], DUR, end_off, 0.2, 0.3, gain=tail_gain)

    # ---- ambience ----
    amb('hotel_lobby.mp3', START['meeting'] - 0.1, START['train'] + 0.15, 0.4, offset=2.0)
    amb('hotel_lobby.mp3', START['shame'] - 0.05, START['again'] + 0.1, 0.3, offset=9.0)

    # ---- 1-2: Paris, 1925: church bells, the SOLD banner slapped on, peeled off, a wink ----
    fx('church_bell.mp3', 0.05, 0.5, -0.4, dur=3.9, align=False, fade_out=1.2)
    fx('stamp.wav', T['sold'], 1.4, 0.15)
    fx('bubble_pop.wav', T['sold'] + 0.03, 0.6, 0.15)
    whoosh(START['street2'], 0.35)
    whoosh(T['back1'] + 0.2, 0.7, fast=True)
    fx('pop_click.wav', T['tried1'] + 0.05, 0.7, 0.25)
    fx('sparkle.wav', T['again1'], 0.8, 0.35)
    # ---- 3: the newspaper spins in; coins pour for "a fortune" ----
    whoosh(START['paper'] + 0.1, 0.55, fast=True)
    fx('newspaper.wav', START['paper'] + 0.4, 2.0, 0.0, start=0.45, dur=1.0)
    for k in range(9):
        fx('coin.wav', T['paying'] + 0.12 + 0.17 * k, 0.75 * (1 - k / 12), 0.4 if k % 2 else -0.4, dur=0.6)
    fx('money_bag.wav', T['fortune'], 1.1, 0.0)
    # ---- 4: the forger stamps his letters ----
    whoosh(START['desk'], 0.45)
    fx('pop_click.wav', T['con'], 0.7, 0.4)
    fx('bubble_pop.wav', T['victor'] - 0.03, 0.8, 0.0)
    for tk in STAMP_TIMES:
        fx('stamp.wav', tk, 1.4, 0.2)
    fx('typewriter_bell.wav', STAMP_TIMES[-1] + 0.3, 0.6, 0.3)
    # ---- 5: the secret meeting at the hotel ----
    whoosh(START['meeting'], 0.45)
    fx('paper_slide.wav', START['meeting'] + 0.15, 0.9, -0.3)
    fx('bubble_pop.wav', T['scrap'] - 0.03, 0.7, 0.0)
    fx('sparkle.wav', T['fancy'] - 0.05, 1.0, 0.2)
    # ---- 6: the pitch: the red X, the falling weight, TOP SECRET ----
    whoosh(START['pitch'], 0.4)
    whoosh(T['scrapping'] + 0.06, 0.6, fast=True)
    whoosh(T['scrapping'] + 0.24, 0.6, fast=True)
    fx('falling_whistle.wav', LANDING - 1.0, 1.1, 0.0, start=0.55, align=False)
    fx('drum_impact.wav', LANDING, 1.5, 0.0, dur=1.3)
    fx('stamp.wav', T['secret4'], 1.5, 0.2)
    # ---- 7: Poisson, starry-eyed ----
    whoosh(START['poisson'], 0.4)
    fx('bubble_pop.wav', T['andre'] - 0.03, 0.8, 0.0)
    fx('sparkle.wav', T['wanted'] - 0.02, 1.0, 0.3)
    # ---- 8: the whispered hint and the empty pocket ----
    whoosh(START['hint'], 0.4)
    fx('clarinet_suspense.wav', START['hint'] + 0.15, 0.9, -0.2, dur=3.4, fade_out=0.4)
    fx('pop_click.wav', T['barely'] + 0.2, 0.7, 0.0)
    # ---- 9: the payment and the bribe ----
    whoosh(START['bribe'], 0.4)
    fx('paper_slide.wav', T['paid7'] + 0.55, 1.0, 0.0)
    fx('paper_slide.wav', T['plus'] + 0.75, 1.0, 0.0)
    fx('coin.wav', T['bribe7'], 0.8, 0.2, dur=0.8)
    fx('sparkle.wav', T['believe'] - 0.02, 0.8, 0.3)
    fx('bubble_pop.wav', T['believe'], 0.7, 0.3)
    # ---- 10: the night train to Austria ----
    whoosh(START['train'], 0.5, fast=True)
    fx('steam_train.mp3', START['train'] - 0.05, 0.9, 0.0, start=3.0, dur=2.6, align=False, fade_out=0.3)
    fx('bubble_pop.wav', T['austria'] - 0.03, 0.7, 0.0)
    # ---- 11: Poisson's shame ----
    whoosh(START['shame'], 0.35)
    fx('sad_trombone.wav', T['embarrassed'] + 0.05, 1.3, -0.1, start=2.06, dur=1.75, align=False, fade_out=0.35)
    # ---- 12: months later, he tries again ----
    fx('church_bell.mp3', T['came9'] - 0.45, 0.4, -0.4, start=3.0, dur=3.0, align=False, fade_out=1.0)
    fx('pop_click.wav', T['tried9'] + 0.05, 0.7, 0.25)
    fx('sparkle.wav', T['again9'], 0.8, 0.35)
    # ---- 13: the police whistle ----
    whoosh(START['police'], 0.45)
    fx('police_whistle.wav', T['police'] - 0.08, 1.2, 0.35)
    # ---- 14: off to America ----
    whoosh(START['ship'], 0.5)
    fx('bubble_pop.wav', T['america'] - 0.03, 0.7, 0.0)
    fx('sparkle.wav', T['america'] + 0.1, 0.6, 0.3)
    # ---- 15: Alcatraz and the fake money ----
    fx('prison_door.wav', START['cell'] + 0.02, 1.3, 0.2)
    fx('bubble_pop.wav', T['alcatraz'] - 0.03, 0.6, 0.0)
    for k in range(3):
        fx('paper_slide.wav', T['printing'] + 0.1 + 0.3 * k, 0.6, 0.3 if k % 2 else -0.3)
    # ---- 16: the death certificate: typed, a ding, then the rimshot ----
    whoosh(START['cert'], 0.45)
    fx('paper_slide.wav', START['cert'] + 0.2, 1.0, 0.0)
    fx('typewriter.mp3', T['apprentice'] - 0.02, 1.7, 0.0, start=6.5, dur=T['salesman_e'] - T['apprentice'] - 0.2, align=False)
    fx('typewriter_bell.wav', T['salesman_e'] - 0.25, 1.0, 0.2)
    fx('drum_joke.wav', T['salesman_e'] + 0.08, 2.4, 0.0)
    # ---- 17: call to action ----
    whoosh(START['cta'], 0.45, fast=True)
    fx('bubble_pop.wav', T['tag'] - 0.05, 0.9, 0.0)
    fx('bubble_pop.wav', T['tag'] + 0.12, 0.7, -0.4)
    fx('sparkle.wav', T['tag'] + 0.4, 0.6, 0.4)
    fx('sparkle.wav', T['bought'] - 0.03, 0.6, -0.3)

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
