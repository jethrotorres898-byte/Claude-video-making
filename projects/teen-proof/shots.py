"""The camera for every shot of "Two high school girls proved the impossible": keys of (time, position, look-at point,
lens in mm, focus distance in m) in the shot's set (A classroom, B bedroom, C conference hall, D the giant diagram,
E city hall; positions are set-local, world.py adds the set's offset). Between keys the camera glides with a slow
start and a slow stop, after Ricks Clips; holds keep a slow push-in. Writes track.json (one entry per frame) for
world.py; edit.py uses camera_at() to place the cast in the same view.

Usage: python shots.py   (writes track.json)
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cues import END, FPS, SET_OF, START, T, shot_at  # noqa: E402

CAM = {
    'hook': [(0.0, (-2.2, -1.9, 1.8), (0.0, 5.0, 1.3), 22, 7.0), (5.6, (-0.95, 2.1, 1.5), (0.0, 5.1, 1.32), 26, 3.1),
             (START['contest'], (-0.8, 2.5, 1.48), (0.0, 5.1, 1.32), 27, 2.7)],
    'contest': [(START['contest'], (3.05, 0.6, 1.6), (4.5, 1.25, 1.6), 30, 1.55), (9.4, (3.0, 0.78, 1.62), (4.5, 1.3, 1.6), 32, 1.5),
                (11.1, (2.6, 4.6, 2.1), (-0.6, 0.9, 0.95), 22, 4.2), (START['theorem'], (2.3, 4.25, 2.0), (-0.7, 0.9, 0.95), 23, 4.0)],
    'theorem': [(START['theorem'], (-3.5, -12.0, 1.0), (0.0, 0.0, 5.2), 20, 11.0), (START['impossible'], (5.5, -11.0, 3.4), (0.4, 0.0, 5.6), 21, 11.0)],
    'impossible': [(START['impossible'], (2.35, -5.3, 2.0), (3.6, -3.4, 1.15), 30, 2.4), (22.9, (2.9, -4.4, 1.7), (3.6, -3.4, 1.15), 32, 1.3),
                   (24.4, (-0.5, -9.5, 3.6), (0.0, 0.0, 6.0), 22, 9.5), (START['didnt'], (-1.5, -9.0, 4.2), (0.0, 0.0, 6.0), 22, 9.5)],
    'didnt': [(START['didnt'], (-0.3, 2.2, 1.0), (0.0, 4.95, 1.2), 24, 2.7), (START['months'], (-0.2, 2.5, 1.02), (0.0, 4.95, 1.22), 25, 2.4)],
    'months': [(START['months'], (-1.65, -1.25, 1.4), (0.25, 1.3, 0.8), 22, 2.85), (START['didit'], (-1.2, -0.55, 1.3), (0.4, 1.35, 0.8), 24, 2.0)],
    'didit': [(START['didit'], (-1.35, -1.0, 1.3), (-0.1, 0.85, 1.25), 24, 2.2), (35.3, (-1.05, -0.55, 1.35), (-0.12, 0.8, 1.45), 26, 1.6),
              (START['teacher'], (-1.0, -0.48, 1.35), (-0.12, 0.8, 1.45), 27, 1.5)],
    'teacher': [(START['teacher'], (0.1, 1.2, 1.6), (1.9, 4.4, 1.3), 22, 3.0), (40.6, (0.35, 1.55, 1.58), (1.9, 4.4, 1.3), 23, 2.7),
                (41.9, (0.75, 2.15, 1.5), (1.45, 3.8, 1.35), 27, 1.75), (START['blewup'], (0.8, 2.25, 1.48), (1.45, 3.8, 1.35), 28, 1.65)],
    'blewup': [(START['blewup'], (-0.9, -1.6, 2.3), (1.6, 11.3, 1.4), 22, 13.0), (START['keys'], (-0.5, -0.2, 2.0), (1.7, 11.3, 1.5), 24, 11.5)],
    'keys': [(START['keys'], (-1.2, -2.8, 0.9), (-0.15, 4.5, 2.1), 24, 7.4), (START['journal'], (-0.7, -0.6, 1.05), (-0.15, 4.5, 2.1), 26, 5.2)],
    'journal': [(START['journal'], (2.45, 2.5, 1.55), (2.95, 4.6, 1.0), 26, 2.1), (START['notmath'], (2.58, 2.85, 1.45), (2.98, 4.55, 0.97), 27, 1.75)],
    'notmath': [(START['notmath'], (-0.5, 0.0, 1.5), (-3.6, 1.85, 1.35), 26, 3.3), (START['cta'], (-1.2, 0.6, 1.45), (-3.6, 1.85, 1.35), 28, 2.6)],
    'cta': [(START['cta'], (-0.55, 3.4, 1.3), (-0.8, 0.95, 1.0), 28, 2.45), (END, (-0.65, 2.8, 1.25), (-0.8, 0.95, 1.0), 30, 1.85)],
}


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def camera_at(t):
    """(set, position, look-at point, lens, focus) at time t, set-local."""
    shot = shot_at(t)
    keys = CAM[shot]
    if t <= keys[0][0]:
        k = keys[0]
        return SET_OF[shot], k[1], k[2], k[3], k[4]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = ease((t - a[0]) / max(1e-6, b[0] - a[0]))
            lerp = lambda p, q: tuple(x + (y - x) * u for x, y in zip(p, q))  # noqa: E731
            return SET_OF[shot], lerp(a[1], b[1]), lerp(a[2], b[2]), a[3] + (b[3] - a[3]) * u, a[4] + (b[4] - a[4]) * u
    k = keys[-1]
    return SET_OF[shot], k[1], k[2], k[3], k[4]


PAPER_N = 24
# Calcea's throws in the bedroom: release times; each ball lands 0.35 s later and adds two papers to the heap (a time-lapse)
THROWS = [28.85 + 0.44 * k for k in range(11)]
FLIGHT = 0.35


def papers_at(t):
    """How many crumpled balls of paper are in (and around) the bin."""
    if t < START['months']:
        return 0
    return min(PAPER_N, 2 + 2 * sum(1 for r in THROWS if r + FLIGHT <= t))


if __name__ == '__main__':
    n = int(round(END * FPS))
    track = []
    for i in range(n):
        t = i / FPS
        s, pos, tgt, lens, focus = camera_at(t)
        track.append({'set': s, 'pos': [round(v, 4) for v in pos], 'tgt': [round(v, 4) for v in tgt], 'lens': round(lens, 3),
                      'focus': round(focus, 3), 'papers': papers_at(t), 'shot': shot_at(t)})
    json.dump(track, open(os.path.join(HERE, 'track.json'), 'w'))
    print(f'{n} frames -> track.json')
