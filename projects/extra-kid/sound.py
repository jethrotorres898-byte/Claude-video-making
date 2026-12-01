"""Soundtrack for "The extra kid in every class photo": the creator's ElevenLabs narration (voice.wav from voice.py),
a horror piano track and real recorded effects from Mixkit, and the creator's Pixabay heartbeat (see SOUNDS.md and
fetch_sounds.py). The camera clicks for the class photo, the count ticks, a drum hits on "25", the hallway hums under a
stuttering tube (in step with the picture's flicker), footsteps, whispers by the old photos, a heartbeat that builds
until the tap on the shoulder, and then everything stops on one hit. Every effect is lined up by its own onset (or its
peak), so hits land on the words; all times come from cues.py, the same timing edit.py animates to.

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
from cues import END, FLICKER_LEVELS, FLICKERS, START, T, VANISH, WALK  # noqa: E402
from synth import SR, Mix, write_wav  # noqa: E402

FPS = 30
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


def flicker_env(n):
    """The tube's brightness per sample: 1, but stuttering through FLICKER_LEVELS during each flicker."""
    e = np.ones(n)
    for t0, d in FLICKERS:
        for k in range(int(round(d * FPS)) + 1):
            a = int((t0 + k / FPS) * SR)
            b = min(n, int((t0 + (k + 1) / FPS) * SR), int((t0 + d) * SR))
            if b > a:
                e[a:b] = FLICKER_LEVELS[k % len(FLICKER_LEVELS)]
    k = int(0.004 * SR)   # no clicks at the steps
    return np.convolve(e, np.ones(k) / k, mode='same')


def build(with_voice=True):
    DUR = END
    m = Mix(DUR)
    SCARE = START['black']   # everything stops here, on the hit

    def fx(name, t, gain=1.0, pan=0.0, start=0.0, dur=None, align=True, fade_out=0.04, peak=False):
        """Places a recording so its onset (or its loudest moment, with peak=True) lands on t (or its start, with
        align=False), at a gain relative to a common loudness for all effects."""
        x = load(name)
        piece = cut(x, start, dur, fade_out=fade_out)
        lead = float(np.argmax(np.abs(piece))) / SR if peak else onset(piece) if align else 0.0
        m.add('sfx', piece * (0.1 / (level(x) + 1e-9)) * gain, t - lead, 1.0, pan)

    def bed(name, t0, t1, gain=1.0, offset=0.0, fade=0.4, fade_out=None, env=None):
        """A stereo bed from t0 to t1 with soft fades (env: an optional gain curve over the whole mix)."""
        x = load(name, stereo=True)
        n = int((t1 - t0) * SR)
        i0 = int(offset * SR)
        seg = np.tile(x, (1, int(np.ceil((i0 + n) / x.shape[1])) + 1))[:, i0:i0 + n].copy()
        fi, fo = int(fade * SR), int((fade if fade_out is None else fade_out) * SR)
        seg[:, :fi] *= np.linspace(0, 1, fi)
        seg[:, -fo:] *= np.linspace(1, 0, fo)
        i = int(t0 * SR)
        k = min(seg.shape[1], m.n - i)
        seg = seg[:, :k] * (0.1 / (level(x) + 1e-9)) * gain
        if env is not None:
            seg = seg * env[i:i + k]
        m.bus('amb')[:, i:i + k] += seg

    # ---- music: the horror piano from the start to the scare, cut dead on the hit; its own quiet ending after ----
    mb = m.bus('music')

    def music_seg(t0, t1, offset, fade_in=0.02, fade_out=0.05, gain=1.0):
        x = load('music.mp3', stereo=True)
        n = int((t1 - t0) * SR)
        seg = x[:, int(offset * SR):int(offset * SR) + n] * gain
        n = seg.shape[1]
        fi, fo = max(1, int(fade_in * SR)), max(1, int(fade_out * SR))
        seg[:, :fi] *= np.linspace(0, 1, fi)
        seg[:, -fo:] *= np.linspace(1, 0, fo)
        i = int(t0 * SR)
        mb[:, i:i + n] += seg[:, :m.n - i]

    music = load('music.mp3', stereo=True)
    tail = music.shape[1] / SR
    music_seg(0.0, SCARE, 0.0, 0.02, 0.04)
    music_seg(START['cta'], DUR, tail - (DUR - START['cta']) - 0.6, 0.3, 0.3, gain=1.4)
    # A held breath while he vanishes: the music sinks under the heartbeat until the tap
    n = m.n
    dip = np.ones(n)
    a, b, c = int((VANISH - 0.3) * SR), int((VANISH + 0.2) * SR), int((T['tapped'] - 0.3) * SR)
    dip[a:b] = np.linspace(1, 0.35, b - a)
    dip[b:c] = 0.35
    dip[c:c + int(0.4 * SR)] = np.linspace(0.35, 1, int(0.4 * SR))
    mb *= dip

    # ---- ambience: a low drone throughout, the class murmuring in the classroom, the tube humming in the hallway ----
    bed('horror_ambience.wav', 0.0, SCARE, 0.3, offset=4.0, fade=0.6, fade_out=0.05)
    bed('horror_ambience.wav', START['cta'], DUR, 0.3, offset=30.0, fade=0.4)
    bed('school_voices.mp3', START['nobody'] - 0.05, START['hallway'] + 0.15, 0.22, offset=30.0, fade=0.2, fade_out=0.3)
    bed('hum.wav', START['hallway'], SCARE, 0.4, offset=1.0, fade=0.5, fade_out=0.05, env=flicker_env(m.n))

    # ---- 0: the class photo is taken, the count, "25" ----
    fx('camera.wav', 0.02, 0.9, 0.0)
    for i in range(0, 24, 2):
        fx('pop_click.wav', 0.35 + i * (T['kids0_e'] - 0.5) / 24, 0.28, (-0.3, 0.3)[i // 2 % 2])
    fx('hit_drum.wav', T['twentyfive'] - 0.02, 1.2, 0.0)
    # ---- 1: into the back row; the sweep builds to "pale kid" ----
    fx('horror_swish.wav', START['backrow'] + 0.05, 0.45, -0.2, peak=True)
    fx('dark_sweep.wav', T['pale'] + 0.05, 0.65, 0.0, peak=True, dur=3.2, fade_out=0.8)
    # ---- 2: close on him; the photo blinks ----
    fx('whoosh_air.wav', START['close'] + 0.05, 0.3, 0.2, peak=True)
    fx('whispers.wav', T['camera'] + 0.1, 0.5, 0.0, start=1.0, dur=0.9, fade_out=0.3)
    # ---- 3: the photo passed around, the shrugs ----
    fx('paper_slide.wav', START['nobody'] + 0.1, 0.6, -0.3)
    fx('bubble_pop.wav', T['nobody3'] + 0.25, 0.6, 0.3)
    fx('whoosh_air.wav', START['teacher'] + 0.04, 0.25, 0.0, peak=True)
    # ---- 4: footsteps into the hallway ----
    ta, tb, cad = WALK
    steps = load('footsteps.wav')
    step = cut(steps, 3.3, 0.32, fade_out=0.12)
    lead = onset(step)
    k = 0
    while ta + (0.25 + 0.5 * k) / cad < tb + 0.05:
        ts = ta + (0.25 + 0.5 * k) / cad
        g = 0.55 * (0.85 + 0.15 * (k % 2)) * min(1.0, 0.45 + 0.15 * k)   # louder as he comes into view
        m.add('sfx', step * (0.1 / (level(steps) + 1e-9)) * g, ts - lead, 1.0, -0.4 + 0.1 * k)
        k += 1
    fx('whispers.wav', T['photos4'] - 0.2, 0.32, 0.3, start=2.5, dur=1.8, fade_out=0.6)
    # ---- 5: frame after frame, a hit on each circle ----
    fx('horror_swish.wav', START['frames'] + 0.1, 0.4, 0.0, peak=True)
    fx('hit_drum.wav', T['was5a'] - 0.22, 0.7, -0.2)
    fx('whoosh_fast.wav', T['y2010'] - 0.05, 0.45, 0.3, peak=True)
    fx('hit_drum.wav', T['was5b'] - 0.25, 0.75, 0.2)
    fx('whoosh_fast.wav', T['y1985'] - 0.02, 0.45, -0.3, peak=True)
    fx('impact.wav', T['was5c'] - 0.12, 0.9, 0.0)
    # ---- 6: his face three times; all three blink ----
    for j in range(3):
        fx('paper_slide.wav', T['same6a'] + 0.16 * j - 0.06, 0.45, (-0.4, 0.0, 0.4)[j])
    fx('whispers.wav', T['same6a'] + 0.2, 0.3, 0.0, start=3.0, dur=3.6, fade_out=1.0)
    fx('horror_swish.wav', T['older'] + 0.05, 0.45, 0.0, peak=True)
    # ---- 7: closer to the front ----
    for j in range(3):
        fx('paper_slide.wav', START['rows'] + 0.08 * j + 0.05, 0.4, (-0.3, 0.0, 0.3)[j])
    for tc in (T['every'] - 0.05, T['standing'] - 0.1, T['closer'] - 0.1):
        fx('hit_drum.wav', tc, 0.4, 0.0)
    fx('hit_drum.wav', T['front'] + 0.02, 0.65, 0.0)
    # ---- 8: one more look; he's gone ----
    fx('whoosh_air.wav', START['look'] + 0.04, 0.25, 0.0, peak=True)
    # The heartbeat: from the last look at the photo to the hit, louder and louder
    hb = load('heartbeat.mp3')
    piece = cut(hb, 0.3, SCARE - START['gone'] - 0.1, fade_out=0.08)
    swell = np.linspace(0.45, 1.25, piece.shape[-1]) ** 1.5
    m.add('sfx', piece * (0.1 / (level(hb) + 1e-9)) * 0.7 * swell, START['gone'] + 0.1 - onset(piece), 1.0, 0.0)
    fx('horror_swish.wav', VANISH + 0.05, 0.55, 0.0, peak=True)
    # ---- 9: the tap on the shoulder, his face, the hit; then nothing ----
    for tt in (T['tapped'], T['tapped'] + 0.2):
        fx('hit_drum.wav', tt, 0.22, 0.3, dur=0.5, fade_out=0.2)
    fx('dark_sweep.wav', T['shoulder'], 0.6, 0.0, peak=True, dur=2.0, fade_out=0.05)
    fx('impact.wav', T['shoulder'] + 0.02, 1.5, 0.0)
    # ---- 10: call to action ----
    fx('camera.wav', START['cta'] + 0.02, 0.5, 0.0)
    fx('bubble_pop.wav', T['send'] - 0.05, 0.8, -0.2)
    fx('pop_click.wav', T['back10'] - 0.05, 0.45, 0.2)

    # Nothing but the hit's tail in the black
    for name in ('music', 'amb'):
        bus = m.bus(name)
        i0, i1 = int(SCARE * SR), int((START['cta'] - 0.02) * SR)
        bus[:, i0:i1] = 0

    # ---- voice, ducking, mix (as in projects/all-nighter/sound.py) ----
    with wave.open(os.path.join(HERE, 'voice.wav')) as f:
        v0 = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float64) / 32768
        assert f.getframerate() == SR
    v0 *= 0.7 / (np.max(np.abs(v0)) + 1e-9)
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
    mus *= (vr * 0.34 / (np.sqrt(np.mean(mus[:, np.any(mus != 0, axis=0)] ** 2)) + 1e-9)) * (1 - 0.5 * env)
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
