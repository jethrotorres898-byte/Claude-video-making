"""Soundtrack for "The new kid was 25": the creator's ElevenLabs narration in its serious read (voice.wav from
voice.py), Mixkit's "Vertigo" (a slow, heartbeat-like pulse) and real recorded effects (see SOUNDS.md). No cartoon
sounds, no share outro.

The music runs as if it never stopped, but it drops out at each turn of the story: on "died" (the real Jay Huntsman),
on "Really" (the cell door slams), on "recognized", and dead on the final hit at "James". Under the drops: a dark room
tone, the hallway's hum, his footsteps walking away, a heartbeat while the Yale student stares. Each place has its
own sound: hallway voices, a race crowd and running feet, a reporter's typewriter at night, birds and the clock tower
at Princeton, crickets by the dorm, a ticking clock for "Ten days later", a siren and police radio, a museum's echo.
The place-and-date labels type on with a typewriter. Every time comes from the narration (words.json) and the shot
plan (shots.json), the same timings edit.py animates to.

Usage: python sound.py out.wav [--no-voice]"""
import json
import math
import os
import re
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
from synth import SR, Mix, write_wav  # noqa: E402

WJ = json.load(open(os.path.join(HERE, 'words.json')))
WORDS, LINES = WJ['words'], WJ['lines']
SHOTS = json.load(open(os.path.join(HERE, 'shots.json')))
TL = sorted(SHOTS.values(), key=lambda s: s['t0'])
END = TL[-1]['t1']
LABEL_DELAY, LABEL_CPS = 0.12, 26.0   # the labels type on (edit.py draws them the same way)
STRIDE = {'walk': 0.95, 'run': 1.7}   # lib/rig3d.py's strides: a foot lands at stride * (1/4 + n/2)


def norm(w):
    return re.sub(r'[^a-z0-9]', '', w.lower())


def cue(line, word=None, k=0):
    if word is None:
        return LINES[line]['s']
    m = [w for w in WORDS if w['line'] == line and norm(w['w']) == norm(word)]
    return m[min(k, len(m) - 1)]['s']


def shot_t(name):
    return SHOTS[name]['t0'], SHOTS[name]['t1']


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
    fi, fo = max(1, min(int(fade_in * SR), y.shape[-1] // 2)), max(1, min(int(fade_out * SR), y.shape[-1] // 2))
    y[..., :fi] *= np.linspace(0, 1, fi)
    y[..., -fo:] *= np.linspace(1, 0, fo)
    return y


def footsteps():
    """(time, gain, pan, kind) of every footfall the cast makes on screen, from the walks and runs in shots.json."""
    out = []
    for s in TL:
        for a in s['actors']:
            for act in a['acts']:
                if act[0] not in STRIDE:
                    continue
                t_start, path, speed = max(act[1], s['t0']), act[2], act[3]
                total = sum(math.dist(p, q) for p, q in zip(path, path[1:]))
                n = 0
                while STRIDE[act[0]] * (0.25 + 0.5 * n) <= total:
                    t = t_start + STRIDE[act[0]] * (0.25 + 0.5 * n) / speed
                    if s['t0'] <= t < s['t1']:
                        out.append((t, s['name'], a['who'], act[0], n))
                    n += 1
    return out


def build(with_voice=True):
    DUR = END
    m = Mix(DUR)

    def fx(name, t, gain=1.0, pan=0.0, start=0.0, dur=None, align=True, fade_in=0.01, fade_out=0.04, peak=False, bus='sfx'):
        x = load(name)
        piece = cut(x, start, dur, fade_in=fade_in, fade_out=fade_out)
        lead = float(np.argmax(np.abs(piece))) / SR if peak else onset(piece) if align else 0.0
        m.add(bus, piece * (0.1 / (level(x) + 1e-9)) * gain, t - lead, 1.0, pan)

    def amb(name, t0, t1, gain=1.0, offset=0.0, fade=0.4, fade_out=None):
        x = load(name, stereo=True)
        n = int((t1 - t0) * SR)
        i0 = int(offset * SR)
        seg = np.tile(x, (1, int(np.ceil((i0 + n) / x.shape[1])) + 1))[:, i0:i0 + n].copy()
        fi, fo = int(fade * SR), int((fade if fade_out is None else fade_out) * SR)
        seg[:, :fi] *= np.linspace(0, 1, fi)
        seg[:, n - fo:] *= np.linspace(1, 0, fo)
        b = m.bus('amb')
        i = int(t0 * SR)
        k = min(seg.shape[1], m.n - i)
        b[:, i:i + k] += seg[:, :k] * (0.1 / (level(x) + 1e-9)) * gain

    def whoosh(at, gain=0.25):
        x = load('whoosh_air.wav')
        p = float(np.argmax(np.abs(x))) / SR
        m.add('sfx', x * (0.1 / (level(x) + 1e-9)) * gain, at + 0.04 - p, 1.0, 0.0)

    # ---- the music: one clock, heard only in the pieces between the story's turns ----
    music = load('music.mp3', stereo=True)
    mb = m.bus('music')
    OFF = 4.8   # the track's first pulse

    def music_on(t0, t1, fade_in=0.05, fade_out=0.05):
        n = int((t1 - t0) * SR)
        i0 = int((OFF + t0) * SR)
        seg = music[:, i0:i0 + n].copy()
        n = seg.shape[1]
        fi, fo = max(1, int(fade_in * SR)), max(1, int(fade_out * SR))
        seg[:, :fi] *= np.linspace(0, 1, fi)
        seg[:, -fo:] *= np.linspace(1, 0, fo)
        i = int(t0 * SR)
        mb[:, i:i + n] += seg[:, :m.n - i]

    died, really, recog, james = cue(3, 'died'), cue(6, 'really'), cue(8, 'recognized'), cue(11, 'james')
    music_on(0.0, died + 0.03, 0.05, 0.04)                        # cut on "died"
    music_on(cue(5), really + 0.02, 0.45, 0.04)                   # back with Princeton; cut as the cell door slams
    music_on(cue(7) - 0.05, recog + 0.03, 0.3, 0.05)              # back with the track team; cut on "recognized"
    music_on(cue(9, 'police') - 0.15, cue(10) + 0.05, 0.35, 0.3)  # the arrest
    music_on(cue(10, 'he') - 0.05, james + 0.02, 0.4, 0.03)       # Harvard; dead on the final hit

    # ---- places ----
    t0, t1 = shot_t('hall_newkid')
    amb('school_voices.mp3', 0.0, cue(0, 'twentyfive') + 0.1, 0.28, offset=3.0, fade=0.25, fade_out=0.15)
    amb('room.mp3', cue(0, 'twentyfive'), shot_t('hall_25')[1], 0.25, fade=0.1)
    amb('school_voices.mp3', *shot_t('class'), 0.14, offset=25.0, fade=0.2)
    amb('room.mp3', *shot_t('class'), 0.2, offset=10.0, fade=0.2)
    amb('stadium.mp3', *shot_t('race'), 0.4, offset=1.0, fade=0.25)
    amb('running.mp3', SHOTS['race']['t0'] + 0.05, SHOTS['race']['t1'], 0.42, offset=1.5, fade=0.3)
    amb('room_dark.mp3', SHOTS['reporter']['t0'], SHOTS['vanish']['t1'], 0.45, fade=0.3, fade_out=0.45)
    amb('hum.wav', *shot_t('vanish'), 0.22, fade=0.2, fade_out=0.45)
    amb('birds.wav', *shot_t('princeton'), 0.25, offset=2.0, fade=0.4)
    amb('crickets.mp3', *shot_t('dorm'), 0.3, fade=0.3)
    amb('room_dark.mp3', SHOTS['cell']['t0'], SHOTS['cell']['t1'], 0.5, offset=20.0, fade=0.05)
    amb('stadium.mp3', *shot_t('track'), 0.35, offset=3.0, fade=0.25)
    amb('running.mp3', *shot_t('track'), 0.35, offset=5.0, fade=0.25)
    amb('room.mp3', *shot_t('library'), 0.28, offset=20.0, fade=0.25)
    amb('stadium.mp3', SHOTS['meet']['t0'], recog + 0.3, 0.3, offset=5.0, fade=0.25, fade_out=0.6)   # falls away as she sees him
    amb('room_dark.mp3', recog - 0.1, SHOTS['stare']['t1'], 0.45, offset=35.0, fade=0.5)
    amb('radio.mp3', cue(9, 'police') + 0.3, SHOTS['arrest']['t1'], 0.2, fade=0.3)
    amb('room_dark.mp3', *shot_t('not_over'), 0.5, offset=50.0, fade=0.1)
    amb('hum.wav', *shot_t('not_over'), 0.2, offset=5.0, fade=0.1)
    amb('room.mp3', SHOTS['museum']['t0'], SHOTS['museum_empty']['t1'], 0.3, offset=30.0, fade=0.3)
    amb('room_dark.mp3', SHOTS['home']['t0'], END, 0.45, offset=10.0, fade=0.3, fade_out=0.8)
    amb('radio.mp3', *shot_t('home'), 0.12, offset=4.0, fade=0.3)
    amb('hum.wav', *shot_t('name'), 0.18, offset=9.0, fade=0.2, fade_out=0.8)

    # ---- the labels type on ----
    tw = load('typewriter.mp3')
    for s in TL:
        for k, (tl, text) in enumerate(s['labels']):
            d = len(text) / LABEL_CPS
            piece = cut(tw, 0.15 + 1.3 * k, d, fade_out=0.05)
            m.add('sfx', piece * (0.1 / (level(tw) + 1e-9)) * 0.3, tl + LABEL_DELAY - onset(piece), 1.0, -0.25)

    # ---- footsteps: the walks (an echoing step per footfall); the runs are the running recording ----
    steps = load('footsteps.wav')
    step = cut(steps, 3.3, 0.32, fade_out=0.12)
    lead = onset(step)
    gains = {'hall_newkid': 0.32, 'vanish': 0.5, 'museum': 0.42, 'arrest': 0.3}   # indoors (an echoing hallway step)
    for t, shot, who, kind, n in footsteps():
        if kind != 'walk' or shot not in gains:
            continue
        g = gains[shot] * (0.88 + 0.12 * (n % 2))
        if shot == 'vanish':
            g *= max(0.25, 1 - 0.13 * n)   # walking away into the dark
        m.add('sfx', step * (0.1 / (level(steps) + 1e-9)) * g, t - lead, 1.0, 0.2 * (1 if n % 2 else -1))

    # ---- 0: Palo Alto High, 1985. "He said he was sixteen. He was twenty-five." ----
    fx('deep_impact.mp3', 0.12, 0.55, 0.0, peak=True)
    fx('paper_slide.wav', SHOTS['hall_sixteen']['cards'][0][1], 0.3, 0.1)
    fx('hit_drum.wav', cue(0, 'twentyfive') + 0.04, 0.85, 0.0)
    fx('heart_impact.mp3', cue(0, 'twentyfive') + 0.04, 0.45, 0.0)
    # ---- 1, 2: Jay Huntsman, the race ----
    whoosh(cue(1), 0.18)
    whoosh(cue(2), 0.22)
    # ---- 3: the reporter's typewriter at night; the record of a baby's death ----
    whoosh(cue(3), 0.15)
    fx('typewriter.mp3', cue(3, 'reporter'), 0.32, 0.25, start=5.1, dur=cue(3, 'found') - cue(3, 'reporter'), fade_out=0.15)
    fx('paper_slide.wav', SHOTS['reporter']['cards'][0][1], 0.4, 0.0)
    fx('heart_impact.mp3', died + 0.02, 0.95, 0.0)
    # ---- 4: "So he disappeared." ----
    fx('dark_sweep.wav', cue(4, 'disappeared') + 0.3, 0.35, 0.0, peak=True, dur=4.5, fade_out=0.6)
    # ---- 5: Princeton, 1988 ----
    fx('deep_impact.mp3', cue(5) + 0.12, 0.4, 0.0, peak=True)
    fx('church_bell.mp3', cue(5) + 0.35, 0.22, 0.3, dur=4.0, fade_out=1.6)
    fx('paper_slide.wav', SHOTS['princeton']['cards'][0][1], 0.42, 0.0)
    fx('hit_drum.wav', cue(5, 'accepted') + 0.12, 0.3, 0.0, dur=1.6, fade_out=0.8)
    fx('typewriter.mp3', SHOTS['princeton']['cards'][1][1], 0.3, -0.1, start=0.15, dur=0.9, fade_out=0.1)
    # ---- 6: the letter; "Really, he was in a Utah prison." ----
    fx('paper_slide.wav', SHOTS['dorm']['cards'][0][1], 0.3, 0.0)
    fx('pencil_scribble.wav', SHOTS['dorm']['cards'][0][1] + 0.15, 0.3, 0.1, dur=1.4, fade_out=0.3)
    fx('prison_door.wav', really + 0.03, 1.0, 0.0)
    fx('heart_impact.mp3', cue(6, 'prison') + 0.02, 0.35, 0.0)
    # ---- 7: the track team, the library ----
    whoosh(cue(7), 0.22)
    whoosh(SHOTS['library']['t0'], 0.15)
    fx('page_turn.wav', cue(7, 'grades') - 0.1, 0.3, 0.2)
    # ---- 8: the meet, 1991; "a Yale student recognized him"; the stare and her memory ----
    fx('deep_impact.mp3', cue(8) + 0.12, 0.4, 0.0, peak=True)
    fx('impact.wav', recog + 0.03, 0.75, 0.0)
    hb = load('heartbeat.mp3')
    hbd = SHOTS['stare']['t1'] - recog + 0.2
    piece = cut(hb, 0.3, hbd, fade_out=0.25)
    m.add('sfx', piece * (0.1 / (level(hb) + 1e-9)) * 0.55 * np.linspace(0.6, 1.2, piece.shape[-1]), recog + 0.25 - onset(piece), 1.0, 0.0)
    fx('swell.mp3', SHOTS['stare']['t0'] + 0.1, 0.35, 0.0, dur=2.6, fade_out=0.6)
    fx('camera.wav', SHOTS['stare']['cards'][0][1] + 0.02, 0.5, 0.0)
    # ---- 9: ten days later: the arrest ----
    fx('tick.mp3', cue(9), 0.42, 0.2, start=0.05, dur=cue(9, 'police') - cue(9) + 0.25, fade_out=0.1)
    fx('siren.mp3', cue(9, 'police') - 0.35, 0.32, -0.3, start=0.4, dur=4.2, fade_in=0.2, fade_out=1.2)
    fx('hit_drum.wav', cue(9, 'thirtyone') + 0.04, 0.8, 0.0)
    # ---- 10: "And it still wasn't over." Harvard, 1993; the empty case; his home ----
    fx('dark_sweep.wav', cue(10, 'over') + 0.1, 0.45, 0.0, peak=True, dur=3.0, fade_out=0.5)
    fx('deep_impact.mp3', cue(10, 'he') + 0.12, 0.4, 0.0, peak=True)
    whoosh(cue(10, 'gems'), 0.15)
    fx('heart_impact.mp3', cue(10, 'fifty') + 0.02, 0.35, 0.0)
    fx('riser.mp3', cue(10, 'missing') + 0.05, 0.3, 0.0, peak=True)
    fx('glass_hit.mp3', cue(10, 'missing') + 0.05, 0.65, 0.0)
    fx('door_creak.wav', SHOTS['home']['t0'] + 0.1, 0.4, 0.2)
    # ---- 11: "His real name: James Hogue." ----
    fx('big_impact.mp3', james + 0.02, 1.0, 0.0, peak=True)

    # ---- voice, ducking, mix (as in projects/braille-15/sound.py) ----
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
    mus *= (vr * 0.42 / (np.sqrt(np.mean(mus[:, np.any(mus != 0, axis=0)] ** 2)) + 1e-9)) * (1 - 0.5 * env)
    sfx = m.bus('sfx') * (vr * 2.2)
    ab = m.bus('amb') * (vr * 1.4) * (1 - 0.35 * env)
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
    fade[fe - int(0.5 * SR):fe] = np.linspace(1, 0, int(0.5 * SR))
    fade[fe:] = 0
    return (out * fade)[:, :fe]


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'mix.wav'
    mix = build('--no-voice' not in sys.argv)
    mix *= 0.89 / (np.max(np.abs(mix)) + 1e-9)
    write_wav(out, mix)
    print(f'wrote {out} ({mix.shape[1] / SR:.2f}s)')
