"""Timing for "The extra kid in every class photo": the narration's word times (words.json from voice.py), the moments
the picture and the sound hang on, and the shot cuts. Shared by edit.py and sound.py."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
NARR = json.load(open(os.path.join(HERE, 'words.json')))
WORDS = NARR['words']
VOICE_END = NARR['duration']
END = VOICE_END + 1.6
LINE = [(ln['s'], ln['e']) for ln in NARR['lines']]


def norm(w):
    return ''.join(c for c in w.lower() if c.isalnum())


def at(word, line=None, n=1, end=False):
    """Start (or end) of the n-th time `word` is spoken, optionally within one line (0-based)."""
    hits = [w for w in WORDS if norm(w['w']) == norm(word) and (line is None or w['line'] == line)]
    return hits[n - 1]['e' if end else 's']


T = {
    # 0: the hook, counting the class
    'twentyfour': at('24'), 'kids0': at('kids'), 'kids0_e': at('kids', end=True), 'but': at('but'), 'photo0': at('photo', 0),
    'there0': at('there', 0), 'twentyfive': at('25'),
    # 1: the back row
    'back1': at('back', 1), 'behind': at('behind'), 'jax1': at('jax', 1), 'stood': at('stood'), 'pale': at('pale'), 'kid1': at('kid', 1),
    'nobody1': at('nobody', 1), 'seen': at('seen'),
    # 2: close on him
    'old2': at('oldfashioned'), 'sweater2': at('sweater', 2), 'tiny': at('tiny'), 'smile': at('smile'), 'staring': at('staring'),
    'camera': at('camera'), 'camera_e': at('camera', end=True),
    # 3: nobody remembered him
    'nobody3': at('nobody', 3), 'remembered': at('remembered'), 'not3': at('not'), 'teacher': at('teacher'),
    'teacher_e': at('teacher', end=True),
    # 4: the hallway
    'so': at('so'), 'went': at('went'), 'hallway': at('hallway'), 'old4': at('old', 4), 'photos4': at('photos'), 'hang': at('hang'),
    # 5: the old photos
    'y2020': at('2020'), 'was5a': at('was', 5, 1), 'y2010': at('2010'), 'was5b': at('was', 5, 2), 'y1985': at('1985'),
    'there5c': at('there', 5, 3), 'was5c': at('was', 5, 3), 'again': at('again'),
    # 6: same kid
    'same6a': at('same', 6, 1), 'kid6': at('kid', 6), 'same6b': at('same', 6, 2), 'sweater6': at('sweater', 6), 'never': at('never'),
    'older': at('older'), 'older_e': at('older', end=True),
    # 7: closer to the front
    'every': at('every'), 'photo7': at('photo', 7), 'standing': at('standing'), 'closer': at('closer'), 'front': at('front'),
    # 8: gone
    'looked': at('looked'), 'photo8': at('photo', 8), 'time8': at('time'), 'time8_e': at('time', end=True), 'and8': at('and', 8),
    'kid8': at('kid', 8), 'gone': at('gone'), 'gone_e': at('gone', end=True),
    # 9: the tap on the shoulder
    'right9': at('right', 9), 'someone': at('someone'), 'tapped': at('tapped'), 'him9': at('him', 9), 'shoulder': at('shoulder'),
    'shoulder_e': at('shoulder', end=True),
    # 10: call to action
    'send': at('send'), 'friend': at('friend'), 'always': at('always'), 'back10': at('back', 10), 'row10': at('row', 10),
}
CUTS = [('hook', 0.0), ('backrow', LINE[1][0] - 0.06), ('close', LINE[2][0] - 0.06), ('nobody', LINE[3][0] - 0.1),
        ('teacher', T['not3'] - 0.12), ('hallway', LINE[4][0] - 0.1), ('frames', LINE[5][0] - 0.1), ('faces', LINE[6][0] - 0.04),
        ('rows', LINE[7][0] - 0.04), ('look', LINE[8][0] - 0.04), ('gone', T['photo8'] + 0.1), ('tap', LINE[9][0] - 0.35),
        ('black', T['shoulder_e'] + 0.08), ('cta', LINE[10][0] - 0.25)]
START = dict(CUTS)
# The hallway light stutters (start, length): once as Jax walks in, then more and more as it gets scary
FLICKERS = [(T['hallway'] + 0.5, 0.2), (T['there5c'] + 0.4, 0.13), (T['looked'] - 0.1, 0.17), (T['and8'] + 0.25, 0.4),
            (T['someone'] + 0.15, 0.2), (T['shoulder'] + 0.05, 0.3)]
# When the extra kid vanishes from this year's photo (in the long flicker before "gone")
VANISH = T['and8'] + 0.35
# Jax walks into the hallway: start, stop and strides per second
WALK = (LINE[4][0] - 0.1, T['old4'] - 0.15, 1.7)
# The tube's brightness in each frame of a stutter, in turn (shared by the picture and the hum)
FLICKER_LEVELS = (0.25, 0.85, 0.35, 0.95, 0.3, 0.7)
