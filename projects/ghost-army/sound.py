"""Soundtrack for "America fooled the Germans with tanks full of air": the creator's ElevenLabs narration (voice.wav
from voice.py), Zaxfacts' jazz and real recorded effects from Mixkit (see SOUNDS.md and fetch_sounds.py). Birds sing
over the Normandy fields and crickets at night; the poked tank squeaks and boings; a stamp slams TOP SECRET; the decoys
hiss up full of air; a little plane drones over the spotter's view and its camera clicks; a tank rumbles and an army
marches out of the loudspeakers, fading as the picture pulls back 15 miles; the radio crackles and pings while a pencil
scribbles; a bike bell rings, the Frenchmen gasp, the jazz stops dead for "The Americans are very strong" and a rimshot
lands after it; twenty stamps thump down; soldiers cheer; a clock ticks faster and faster through fifty years; and a
fanfare and an ovation greet the medal, before the jazz's own ending under the call to action. Every effect is lined
up by its own onset (or its peak), so hits land on the words; all times come from cues.py, the same timing edit.py
animates to.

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

    def poke(at, gain=1.0):
        """A finger in a rubber tank: a squeak and a boing."""
        fx('squeak.wav', at, 0.6 * gain, -0.3, dur=0.45, fade_out=0.1)
        fx('boing.wav', at + 0.03, 0.9 * gain, -0.2)

    # ---- music: Zaxfacts' jazz under the story, stopped dead for "The Americans are very strong", back for the
    # tricks, then its own ending under the call to action (as in projects/cottingley) ----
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

    stop = T['so7'] - 0.08
    end_len = DUR - START['cta']
    end_off = total - 3.0 - end_len
    body = music[:, int(1.6 * SR):int((1.6 + stop) * SR)]
    tail = music[:, int(end_off * SR):int((total - 3.0) * SR)]
    tail_gain = float(np.clip(np.sqrt(np.mean(body ** 2)) / (np.sqrt(np.mean(tail ** 2)) + 1e-9) * 1.1, 0.6, 2.8))
    music_seg(0.0, stop, 1.6, 0.4, 0.08)
    music_seg(START['tricks'], START['cta'], 1.6 + stop, 0.3, 0.3)
    music_seg(START['cta'], DUR, end_off, 0.3, 0.3, gain=tail_gain)

    # ---- ambience: birds by day, crickets by night ----
    for (a, b, off) in ((0.0, START['job'] + 0.1, 0.0), (START['scale'] - 0.05, START['speakers'] + 0.1, 6.0),
                        (START['bikes'] - 0.05, START['tricks'] + 0.1, 12.0), (START['cta'] - 0.05, DUR, 18.0)):
        amb('birds.wav', a, b, 0.5, offset=off, fade=0.25)
    for (a, b, off) in ((START['pump'] - 0.05, START['sky'] + 0.1, 0.0), (START['speakers'] - 0.05, START['radio'] + 0.1, 5.0)):
        amb('crickets.mp3', a, b, 0.6, offset=off, fade=0.25)

    # ---- 0: the hook: the German spots a tank; the GI pokes it ----
    fx('pop_click.wav', T['ww2'] - 0.08, 0.6, 0.0)
    whoosh(T['germans'] - 0.3, 0.3)
    fx('gasp.wav', T['germans'] + 0.02, 0.7, 0.4)
    whoosh(T['tanks0'] + 0.4, 0.35, fast=True)
    poke(T['full'] + 0.08)
    # ---- 1: a secret unit of 1,100 soldiers: the Ghost Army; artists ----
    whoosh(START['unit'], 0.3)
    fx('stamp.wav', T['secret1'] - 0.03, 1.2, 0.0)
    fx('pop_click.wav', T['n1100'] - 0.1, 0.7, 0.0)
    fx('horror_swish.wav', T['ghost'] - 0.1, 0.35, 0.0, peak=True)
    fx('sparkle.wav', T['ghost'] + 0.1, 0.5, 0.2)
    fx('pencil_scribble.wav', T['lots'] + 0.1, 0.45, 0.3)
    fx('sparkle.wav', T['artists'], 0.55, 0.3)
    # ---- 2: the job: the real army slips away, a fake one appears ----
    fx('paper_slide.wav', START['job'] + 0.04, 0.6, 0.0)
    for i in range(5):
        fx('pop_click.wav', T['job'] + 0.08 * i, 0.35, -0.4)
    for i in range(0, 9, 3):
        fx('bubble_pop.wav', T['huge'] - 0.1 + 0.06 * i, 0.45, 0.4)
    fx('pop_click.wav', T['enemy2'] - 0.2, 0.5, 0.3)
    whoosh(T['somewhere'], 0.35)
    fx('drum_impact.wav', T['wasnt'], 0.45, 0.2, dur=0.9, fade_out=0.3)
    # ---- 3: pumping them up at night ----
    whoosh(START['pump'], 0.3)
    fx('inflate_quick.wav', T['pumped'] - 0.15, 0.6, 0.1, start=0.35, dur=1.6, align=False, fade_in=0.05, fade_out=0.25)
    fx('inflate.wav', T['pumped'] - 0.2, 0.3, -0.4, start=1.2, dur=1.8, align=False, fade_in=0.1, fade_out=0.3)
    fx('squeak.wav', T['tanks3'] + 0.33, 0.45, 0.1, start=0.6, dur=0.5, fade_out=0.15)
    fx('inflate_quick.wav', T['trucks'] - 0.15, 0.5, -0.3, start=1.0, dur=0.7, align=False, fade_in=0.03, fade_out=0.2)
    fx('inflate_quick.wav', T['airplanes'] - 0.15, 0.5, 0.4, start=1.8, dur=0.7, align=False, fade_in=0.03, fade_out=0.2)
    fx('sparkle.wav', T['airplanes'] + 0.3, 0.45, 0.4)
    # ---- 4: from the sky (a little plane drones over, the camera clicks) ----
    fx('plane.wav', START['sky'] + 1.0, 0.5, 0.0, dur=3.0, fade_in=0.4, fade_out=0.8, peak=True)
    fx('camera.wav', T['real'], 0.9, 0.0)
    # ---- 5: 93 pounds ----
    whoosh(START['scale'], 0.3)
    whoosh(T['tank4'] - 0.2, 0.3, fast=True)
    poke(T['tank4'] + 0.12, 0.8)
    fx('pop_click.wav', T['n93'] - 0.05, 0.7, 0.0)
    fx('sparkle.wav', T['n93'] + 0.1, 0.45, 0.0)
    # ---- 6: the loudspeakers: tanks and marching soldiers, then heard from 15 miles away ----
    whoosh(START['speakers'], 0.3)
    fx('radio_ping.wav', T['blasted'] - 0.12, 0.5, -0.3)
    fx('tank.wav', T['blasted'] - 0.05, 0.6, -0.2, start=2.0, dur=T['hear'] + 0.4 - T['blasted'], align=False, fade_in=0.3, fade_out=0.6)
    fx('tank.wav', T['hear'] + 0.1, 0.2, 0.3, start=2.0 + T['hear'] + 0.15 - T['blasted'], dur=T['away'] + 0.8 - T['hear'], align=False,
       fade_in=0.4, fade_out=0.6)
    fx('march.wav', T['soldiers5'] - 0.1, 0.5, 0.2, dur=T['hear'] + 0.4 - T['soldiers5'], align=False, fade_in=0.2, fade_out=0.5)
    fx('march.wav', T['hear'] + 0.1, 0.18, 0.4, start=T['hear'] + 0.15 - T['soldiers5'], dur=T['away'] + 0.8 - T['hear'], align=False,
       fade_in=0.4, fade_out=0.6)
    fx('pop_click.wav', T['tanks5'] - 0.02, 0.45, 0.2)
    fx('pop_click.wav', T['tanks5'] + 0.33, 0.45, 0.4)
    fx('pop_click.wav', T['soldiers5'] - 0.02, 0.45, 0.3)
    whoosh(T['hear'] - 0.1, 0.4)
    fx('pop_click.wav', T['n15'] - 0.03, 0.6, 0.3)
    # ---- 7: fake radio messages ----
    whoosh(START['radio'], 0.3)
    fx('static.wav', START['radio'] + 0.05, 0.12, 0.0, start=2.0, dur=START['bikes'] - START['radio'] - 0.1, align=False, fade_in=0.2, fade_out=0.3)
    fx('radio_ping.wav', T['sent'] - 0.1, 0.55, -0.2)
    fx('radio_ping.wav', T['sent'] + 0.25, 0.4, 0.2)
    fx('bubble_pop.wav', T['fake'] - 0.12, 0.7, -0.2)
    for k in range(3):
        fx('pencil_scribble.wav', START['radio'] + 0.5 + 1.1 * k, 0.3, 0.3)
    fx('gasp.wav', T['overhear'], 0.65, 0.3)
    fx('bubble_pop.wav', T['overhear'] + 0.02, 0.6, 0.3)
    # ---- 8: the two Frenchmen on bikes; four GIs lift a tank; "The Americans are very strong." ----
    fx('bike_ride.wav', T['frenchmen'], 0.5, -0.4, dur=3.2, fade_in=0.3, fade_out=0.6, peak=True)
    fx('bike_bell.wav', T['bikes'], 0.6, -0.4)
    fx('gasp.wav', T['saw'], 0.7, -0.3)
    whoosh(T['four'], 0.3)
    whoosh(T['lift'] + 0.05, 0.45)
    fx('sparkle.wav', T['lift'] + 0.6, 0.55, 0.3)
    fx('bubble_pop.wav', T['americans'] - 0.32, 0.7, 0.0)
    fx('drum_joke.wav', T['strong_e'] + 0.05, 0.75, 0.0)
    # ---- 9: more than 20 tricks: the stamps thump down; the soldiers cheer ----
    s0, s1 = T['pulled'], T['tricks'] + 0.6
    for i in range(20):
        fx('stamp.wav', s0 + (s1 - s0) * i / 19, 0.45, (-0.35, 0.35)[i % 2])
    fx('drum_impact.wav', s1 + 0.05, 0.4, 0.0, dur=0.9, fade_out=0.3)
    fx('cheer.wav', T['saving'] - 0.15, 0.55, 0.0, fade_out=0.4)
    fx('sparkle.wav', T['thousands'], 0.45, 0.0)
    # ---- 10: fifty years of silence ----
    whoosh(START['secret'], 0.3)
    fx('paper_slide.wav', START['secret'] + 0.1, 0.5, 0.0)
    fx('stamp.wav', T['secret9'] - 0.03, 1.2, 0.0)
    clock = load('clock.wav')
    tick = cut(clock, 0.22, 0.24, fade_out=0.08)
    tt, gap = T['quiet'], 0.3
    while tt < T['years'] + 0.25:   # ticking faster and faster through the years
        m.add('sfx', tick * (0.1 / (level(tick) + 1e-9)) * 0.55, tt - onset(tick), 1.0, -0.2)
        tt += gap
        gap = max(0.07, gap * 0.84)
    fx('drum_impact.wav', T['n50'], 0.55, 0.0, dur=1.1, fade_out=0.4)
    # ---- 11: 2022: the gold medal ----
    whoosh(START['medal'], 0.3)
    fx('pop_click.wav', T['y2022'] - 0.08, 0.6, 0.0)
    fx('sparkle.wav', T['awarded'] - 0.2, 0.5, 0.3)
    fx('fanfare.wav', T['medal'] - 0.05, 0.5, 0.0, dur=2.6, fade_out=0.8)
    fx('ovation.wav', T['medal'] - 0.2, 0.35, 0.0, fade_out=0.6)
    fx('sparkle.wav', T['medal'] + 0.1, 0.55, 0.2)
    # ---- 12: call to action ----
    whoosh(START['cta'], 0.4, fast=True)
    fx('bubble_pop.wav', T['send'] - 0.05, 0.9, -0.2)
    poke(T['balloon'] + 0.08, 0.9)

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
