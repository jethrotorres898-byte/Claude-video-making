"""The shot plan for "The new kid was 25", timed to the narration (words.json): where each shot is (the school, the
university, or this video's sets), its time of day and lights, its camera, the camera's slow push, who stands where
and what they do, and the labels and cards on top. Writes shots.json for bg.py, actors.py and edit.py.

Each shot can also list `extras` (still bystanders bg.py draws), `occluders` (set pieces in front of the actors, which
hide them in actors.py), `hide` (collections or objects to leave out) and `props` (stage.py's typewriter).

Actions (times in seconds of the video): ('walk', t, [(x, y), ...], speed), ('run', t, path, speed),
('idle', t0, t1), ('look', t, yaw, pitch), ('point', t0, t1, side), ('hands_up', t0, t1), ('talk', t0, t1).
Usage: python shots.py"""
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
WJ = json.load(open(os.path.join(HERE, 'words.json')))
WORDS, LINES, END = WJ['words'], WJ['lines'], WJ['duration']


def norm(w):
    return re.sub(r'[^a-z0-9]', '', w.lower())


def cue(line, word=None, k=0):
    """When a line starts, or the k-th time `word` is said in it."""
    if word is None:
        return LINES[line]['s']
    hits = [w for w in WORDS if w['line'] == line and norm(w['w']) == norm(word)]
    return hits[k]['s']


def face_to(at, pos):
    """The facing (degrees, 0 = towards -y) that turns someone at `at` towards the point `pos`."""
    return math.degrees(math.atan2(pos[0] - at[0], -(pos[1] - at[1])))


def A(who, at, facing, acts=(), z=0.0, expr=None):
    return dict(who=who, at=[at[0], at[1], z], facing=facing, acts=list(acts), expr=expr)


def E(who, at, facing, yaw=0.0, pitch=0.0, expr=None):
    """A still bystander, drawn into the background by bg.py (not animated)."""
    return dict(who=who, at=[at[0], at[1], 0.0], facing=facing, yaw=yaw, pitch=pitch, expr=expr)


S = []


def shot(name, t0, blend, area, time, cam, inside=True, move=(1.0, 1.08, (0.5, 0.5), (0.5, 0.48)), actors=(), labels=(),
         cards=(), fx=(), **kw):
    S.append(dict(name=name, t0=round(t0, 3), blend=blend, area=area, time=time, inside=inside, cam=cam, move=list(move),
                  actors=list(actors), labels=list(labels), cards=list(cards), fx=list(fx), **kw))


def C(pos, tgt, lens, fstop=None, focus=None):
    c = dict(pos=list(pos), tgt=list(tgt), lens=lens)
    if fstop:
        c.update(fstop=fstop, focus=focus)
    return c


NIGHT_HALL = dict(fill=0.05, ceiling=0.05, exposure=-0.1,
                  lamps=[dict(pos=[6.6, 9.55, 2.25], energy=190, color=[1.0, 0.62, 0.3], size=0.5),
                         dict(pos=[3.4, 11.1, 2.3], energy=110, color=[0.4, 0.58, 1.0], size=0.8)])
he0, he1, he2 = cue(0, 'he', 0), cue(0, 'he', 1), cue(0, 'he', 2)

# ---- 1985, Palo Alto High
shot('hall_newkid', 0.0, 'school', 'hallway', 'morning', C((7.6, 9.7, 1.25), (-1.0, 10.75, 1.15), 26, 2.8, 4.2),
     move=(1.0, 1.1, (0.5, 0.5), (0.52, 0.5)),
     actors=[A('hogue_hs', (-1.6, 10.6), 90, [('walk', 0.0, [(-1.6, 10.6), (3.8, 10.4)], 1.25)]),
             A('maya', (2.4, 11.25), 180, [('idle', 0, 4), ('look', 1.7, 60, 0)]),
             A('kenji', (5.3, 9.75), 300, [('idle', 0, 4), ('look', 2.1, -40, 0)]),
             A('benny', (0.4, 9.75), 30, [('idle', 0, 4)])],
     labels=[(0.4, 'PALO ALTO HIGH SCHOOL, 1985')])
shot('hall_sixteen', he0, 'school', 'hallway', 'morning', C((5.7, 9.75, 1.45), (3.5, 10.45, 1.35), 35, 2.4, 2.3),
     move=(1.0, 1.1, (0.5, 0.45), (0.5, 0.42)),
     actors=[A('hogue_hs', (3.6, 10.4), face_to((3.6, 10.4), (5.7, 9.75)), [('idle', he0, he2 + 1)], expr='smile')],
     cards=[('16.png', he1 + 0.15, he2 - 0.05, (0.5, 0.25), 0.42)])
shot('hall_25', he2, 'school', 'hallway', 'morning', C((4.8, 9.95, 1.42), (3.6, 10.4, 1.37), 55, 2.0, 1.3),
     move=(1.0, 1.14, (0.5, 0.42), (0.5, 0.4)), tint=[0.86, 0.86, 0.9],
     actors=[A('hogue_hs', (3.6, 10.4), face_to((3.6, 10.4), (4.8, 9.95)), [('idle', he2, cue(1) + 1)], expr='serious')],
     cards=[('stamp25.png', cue(0, 'twentyfive') + 0.05, cue(1) - 0.05, (0.5, 0.24), 0.46)])
shot('class', cue(1), 'school', 'class104', 'morning', C((17.2, 3.0, 1.35), (21.6, 4.6, 1.3), 26, 4.0, 4.2),
     occluders=['desk.091', 'desk.092', 'desk.093', 'chair.095', 'chair.096', 'chair.097'],
     actors=[A('hogue_hs', (20.4, 3.4), face_to((20.4, 3.4), (17.2, 3.0)), [('idle', cue(1), cue(2))], expr='smile'),
             A('hale', (21.0, 5.3), face_to((21.0, 5.3), (20.4, 3.4)) - 20, [('idle', cue(1), cue(2)), ('look', cue(1) + 0.6, 20, 5)])],
     labels=[(cue(1) + 0.3, '"JAY HUNTSMAN, 16"'), (cue(1, 'orphan'), 'AN ORPHAN FROM NEVADA')])
shot('race', cue(2), 'sets', 'Field', 'morning', C((140.0, 62.3, 1.0), (160.0, 62.2, 1.15), 40, 5.6, 10.0), inside=False,
     move=(1.0, 1.06, (0.5, 0.5), (0.5, 0.48)),
     actors=[A('hogue_run', (161.6, 62.2), 270, [('run', cue(2), [(161.6, 62.2), (143.2, 62.2)], 4.2)], expr='serious'),
             A('runner1', (172.0, 61.5), 270, [('run', cue(2), [(172.0, 61.5), (156.0, 61.5)], 3.6)], expr='serious'),
             A('runner2', (175.5, 62.9), 270, [('run', cue(2), [(175.5, 62.9), (160.0, 62.9)], 3.4)], expr='serious')],
     extras=[E('fan1', (151.0, 59.4), 180, yaw=-35), E('fan2', (155.6, 59.3), 175, yaw=-40, expr='smile'),
             E('fan6', (160.2, 59.5), 185, yaw=-30), E('fan3', (166.0, 59.4), 180, yaw=-45),
             E('fan4', (152.6, 65.0), 0, yaw=35, expr='smile'), E('fan5', (157.2, 65.2), 5, yaw=40),
             E('fan1', (162.6, 65.0), 355, yaw=30), E('fan2', (168.2, 65.1), 0, yaw=45)],
     labels=[(cue(2) + 0.3, 'STANFORD, OCT. 1985')])
shot('reporter', cue(3), 'school', 'office', 'night', C((7.9, 5.7, 1.32), (8.45, 7.9, 1.08), 26, 2.8, 2.4),
     fill=0.25, lamps=[dict(pos=[7.3, 7.5, 1.6], energy=60, color=[1.0, 0.7, 0.4], size=0.3)],
     props=[dict(kind='typewriter', at=[8.45, 7.3, 0.77], rot=0)], occluders=['teacher_desk.006', 'typewriter'],
     actors=[A('reporter', (8.62, 8.1), 0, [('idle', cue(3), cue(4)), ('look', cue(3), 0, 28)])],
     cards=[('record.png', cue(3, 'died') - 0.2, cue(4) - 0.05, (0.5, 0.3), 0.8)])
shot('vanish', cue(4), 'school', 'hallway', 'night', C((7.6, 9.7, 1.25), (-1.0, 10.75, 1.15), 26, 2.8, 4.2), **NIGHT_HALL,
     actors=[A('hogue_hs', (3.6, 10.4), 270, [('walk', cue(4), [(3.6, 10.4), (-3.5, 10.6)], 1.4)])],
     fx=[('fade_out', cue(5) - 0.45, cue(5))])
# ---- 1988, Princeton and Utah
shot('princeton', cue(5), 'university', 'exterior', 'morning', C((0.9, -13.0, 1.3), (0.0, 6.0, 4.0), 26), inside=False,
     hide=['banners'], occluders=['lamppost.002', 'lamppost.006', 'lamppost.017', 'lamppost.019', 'bench.007', 'bench.008'],
     move=(1.0, 1.08, (0.5, 0.55), (0.5, 0.5)),
     actors=[A('hogue_pu', (0.4, -10.4), 0, [('walk', cue(5), [(0.4, -10.4), (0.2, -4.0)], 1.1)]),
             A('maya', (-2.6, -6.15), 270, [('walk', cue(5), [(-2.6, -6.15), (5.0, -5.95)], 1.0)]),
             A('kenji', (4.5, -9.6), 90, [('walk', cue(5) + 0.5, [(4.5, -9.6), (-3.5, -9.7)], 1.05)])],
     labels=[(cue(5) + 0.3, 'PRINCETON UNIVERSITY, 1988')],
     cards=[('accepted.png', cue(5, 'accepted') - 0.1, cue(5, 'alexi') - 0.1, (0.5, 0.3), 0.7),
            ('alexi.png', cue(5, 'alexi') - 0.05, cue(6) - 0.05, (0.5, 0.3), 0.62)], fx=[('fade_in', cue(5), 0.35)])
shot('dorm', cue(6), 'university', 'dorm', 'night', C((-12.45, -18.7, 7.85), (-14.05, -19.32, 7.72), 28, 2.8, 1.75),
     hide=['office_chair.001'], occluders=['dorm'],
     actors=[A('hogue_pu', (-14.05, -19.32), 180, [('idle', cue(6), cue(6, 'really')), ('look', cue(6), 0, 30)], z=6.2)],
     cards=[('letter.png', cue(6, 'care') - 0.2, cue(6, 'really') - 0.05, (0.5, 0.3), 0.74)])
shot('cell', cue(6, 'really'), 'sets', 'Cell', 'morning', C((1.2, -1.6, 1.5), (1.5, 2.0, 1.15), 32, 2.8, 3.0),
     move=(1.0, 1.12, (0.5, 0.5), (0.5, 0.46)), tint=[0.9, 0.92, 1.0], occluders=['cell'],
     actors=[A('hogue_jail', (1.4, 1.5), 0, [('idle', cue(6, 'really'), cue(7)), ('look', cue(6, 'really'), 0, 12)], expr='serious')],
     labels=[(cue(6, 'really') + 0.2, 'UTAH, 1988')])
shot('track', cue(7), 'sets', 'Field', 'morning', C((181.0, -42.0, 0.75), (150.0, -40.4, 1.0), 28, 4.0, 8.0), inside=False,
     move=(1.0, 1.05, (0.5, 0.5), (0.5, 0.49)),
     actors=[A('hogue_track', (167.8, -40.77), 90, [('run', cue(7), [(167.8, -40.77), (176.4, -40.77)], 3.6)], expr='serious'),
             A('runner1', (166.6, -39.55), 90, [('run', cue(7), [(166.6, -39.55), (175.0, -39.55)], 3.5)], expr='serious'),
             A('runner2', (166.0, -38.33), 90, [('run', cue(7), [(166.0, -38.33), (174.2, -38.33)], 3.45)], expr='serious')])
shot('library', cue(7, 'got', 0), 'university', 'library', 'morning', C((-24.4, 9.8, 1.6), (-32.0, 9.8, 1.4), 22, 4.0, 3.2),
     actors=[A('hogue_pu', (-27.6, 9.6), 100, [('idle', cue(7, 'got', 0), cue(8)), ('look', cue(7, 'got', 0), 0, 32)])])
# ---- 1991, the track meet and the arrest
YALE, HOGUE_AT = (19.02, 16.64), (23.18, 18.26)
shot('meet', cue(8), 'school', 'gym', 'morning', C((17.0, 14.0, 1.5), (25.0, 20.0, 1.0), 24, 4.0, 7.0),
     actors=[A('hogue_track', HOGUE_AT, face_to(HOGUE_AT, (17.0, 14.0)) + 35, [('idle', cue(8), cue(9))]),
             A('runner1', (25.16, 18.12), face_to((25.16, 18.12), HOGUE_AT), [('idle', cue(8), cue(9))]),
             A('runner2', (22.96, 20.22), face_to((22.96, 20.22), HOGUE_AT), [('idle', cue(8), cue(9))]),
             A('yale', YALE, face_to(YALE, HOGUE_AT), [('idle', cue(8), cue(9))])],
     labels=[(cue(8) + 0.3, 'HARVARD-YALE-PRINCETON MEET'), (cue(8) + 0.6, 'FEB. 16, 1991')])
STARE_CAM = (20.43, 16.30, 1.15)
shot('stare', cue(8, "she'd"), 'school', 'gym', 'morning', C(STARE_CAM, (YALE[0], YALE[1], 1.11), 50, 2.0, 1.45),
     move=(1.0, 1.16, (0.5, 0.45), (0.5, 0.43)),
     actors=[A('yale', YALE, face_to(YALE, HOGUE_AT), [('idle', cue(8, "she'd"), cue(9))], expr='serious')],
     cards=[('flash_palo.png', cue(8, 'palo') - 0.1, cue(9) - 0.05, (0.5, 0.24), 0.62)])
shot('arrest', cue(9), 'school', 'lab', 'morning', C((8.7, 22.6, 1.55), (8.7, 16.5, 1.0), 30, 4.0, 3.2),
     occluders=['lab_bench.003', 'lab_bench.004', 'lab_bench.005', 'lab_bench.006'],
     actors=[A('hogue_pu', (8.7, 19.6), 180,
               [('idle', cue(9), cue(10)), ('look', cue(9), 0, 25), ('look', cue(9, 'police') + 0.2, -65, 0),
                ('hands_up', cue(9, 'pulled') + 0.2, cue(10) + 0.3)]),
             A('banks', (8.2, 14.9), 0, [('walk', cue(9) + 0.2, [(8.2, 14.9), (8.25, 17.9)], 1.5), ('idle', cue(9) + 2.3, cue(10))]),
             A('cop2', (9.25, 14.7), 0, [('walk', cue(9) + 0.45, [(9.25, 14.7), (9.2, 17.6)], 1.5), ('idle', cue(9) + 2.5, cue(10))])],
     labels=[(cue(9) + 0.3, 'ARRESTED: FEB. 26, 1991')],
     cards=[('n31.png', cue(9, 'thirtyone') - 0.05, cue(10) - 0.05, (0.5, 0.24), 0.4)])
# ---- and it still wasn't over: 1993, Harvard
shot('not_over', cue(10), 'school', 'hallway', 'night', C((6.35, 9.95, 1.15), (5.2, 10.45, 0.98), 50, 2.0, 1.4), **NIGHT_HALL,
     move=(1.0, 1.1, (0.5, 0.45), (0.5, 0.42)),
     actors=[A('jax', (5.2, 10.45), face_to((5.2, 10.45), (6.35, 9.95)), [('idle', cue(10), cue(10, 'he') + 0.5),
                                                                        ('talk', cue(10), cue(10, 'he') - 0.15)], expr='serious')])
shot('museum', cue(10, 'he'), 'sets', 'Museum', 'morning', C((27.5, 0.6, 1.6), (23.0, 5.5, 1.0), 24, 4.0, 4.5),
     occluders=['museum'],
     actors=[A('hogue_hv', (26.6, 3.8), 270, [('walk', cue(10, 'he'), [(26.6, 3.8), (23.6, 3.8)], 0.75), ('look', cue(10, 'he') + 0.5, 35, 20)])],
     labels=[(cue(10, 'he') + 0.3, 'HARVARD MINERALOGICAL MUSEUM, 1993')])
shot('museum_empty', cue(10, 'gems'), 'sets', 'Museum', 'morning', C((22.0, 1.15, 1.85), (22.0, 2.55, 0.88), 32, 4.0, 1.7),
     hide=['MuseumGems'], move=(1.0, 1.12, (0.5, 0.5), (0.5, 0.5)),
     cards=[('50k.png', cue(10, 'fifty') - 0.05, cue(10, 'they') - 0.05, (0.5, 0.3), 0.7)])
shot('home', cue(10, 'they'), 'sets', 'Apartment', 'night', C((42.1, 0.8, 1.35), (42.1, 2.4, 0.85), 32, 2.8, 1.7),
     move=(1.0, 1.2, (0.5, 0.55), (0.5, 0.55)))
shot('name', cue(11), 'school', 'hallway', 'night', C((6.45, 9.9, 1.4), (5.2, 10.45, 1.27), 42, 2.0, 1.5), **NIGHT_HALL,
     move=(1.0, 1.12, (0.5, 0.42), (0.5, 0.4)), tint=[0.7, 0.72, 0.8],
     actors=[A('hogue_hs', (5.2, 10.45), face_to((5.2, 10.45), (6.35, 9.95)), [('idle', cue(11), END + 2)], expr='serious')],
     cards=[('name.png', cue(11, 'james') - 0.1, END + 1.6, (0.5, 0.75), 0.9)], fx=[('fade_out', END + 1.1, END + 1.6)])

for a, b in zip(S, S[1:]):
    a['t1'] = b['t0']
S[-1]['t1'] = round(END + 1.6, 3)
json.dump({s['name']: s for s in S}, open(os.path.join(HERE, 'shots.json'), 'w'), indent=1)
print(len(S), 'shots,', S[-1]['t1'], 's')
for s in S:
    print(f"{s['name']:14s} {s['t0']:6.2f} - {s['t1']:6.2f}  {s['blend']}/{s['area']}  {len(s['actors'])} actors")
