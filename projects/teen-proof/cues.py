"""Timing for "Two high school girls proved the impossible": the narration's word times (words.json from voice.py),
the moments the picture and the sound hang on, and the shot cuts. Shared by shots.py, edit.py and sound.py."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
NARR = json.load(open(os.path.join(HERE, 'words.json')))
WORDS = NARR['words']
VOICE_END = NARR['duration']
END = VOICE_END + 1.6
FPS = 30
LINE = [(ln['s'], ln['e']) for ln in NARR['lines']]


def norm(w):
    return ''.join(c for c in w.lower() if c.isalnum())


def at(word, line=None, n=1, end=False):
    """Start (or end) of the n-th time `word` is spoken, optionally within one line (0-based)."""
    hits = [w for w in WORDS if norm(w['w']) == norm(word) and (line is None or w['line'] == line)]
    return hits[n - 1]['e' if end else 's']


T = {
    # 0: the hook
    'girls0': at('girls', 0), 'mathematicians': at('mathematicians'), 'impossible0': at('impossible', 0), 'n500': at('$500'), 'prize': at('prize'),
    # 1: the contest
    'y2022': at('2022'), 'school1': at('school', 1), 'orleans': at('orleans'), 'contest': at('contest'), 'bonus': at('bonus'),
    'question': at('question'),
    # 2: the theorem
    'prove': at('prove'), 'pythagorean': at('pythagorean'), 'n2000': at('2,000'), 'brand': at('brand'), 'way': at('way'),
    # 3: thought impossible
    'trig3': at('trigonometry', 3), 'thought': at('thought'), 'impossible3': at('impossible', 3), 'because': at('because'),
    'trig3b': at('trigonometry', 3, 2), 'built': at('built'), 'rule3': at('rule', 3),
    # 4: they didn't know
    'but4': at('but', 4), 'know': at('know'),
    # 5: months, the trash can
    'months': at('months'), 'trash': at('trash'), 'filled': at('filled'), 'crumpled': at('crumpled'), 'paper': at('paper'),
    # 6: they did it
    'did6': at('did', 6), 'trig6': at('trigonometry', 6),
    # 7: the teacher; "Are you joking?"
    'teacher': at('teacher'), 'present': at('present'), 'conference': at('conference'), 'asked': at('asked'), 'joking': at('joking'),
    # 8: it blew up; the keys to the city; a shoutout
    'blew': at('blew'), 'keys': at('keys'), 'city': at('city'), 'shoutout': at('shoutout'), 'obama': at('obama'),
    # 9: the journal
    'journal': at('journal'), 'published': at('published'), 'ten': at('ten'), 'proofs': at('proofs'),
    # 10: not going into math
    'neither': at('neither'), 'math10': at('math', 10), 'joked': at('joked'), 'expect': at('expect'), 'much': at('much'),
    # 11: call to action
    'send': at('send'), 'friend': at('friend'), 'bad': at('bad'), 'math11': at('math', 11),
}
# Shot cuts (each shot is in one set: A classroom, B bedroom, C conference hall, D the giant diagram, E city hall)
CUTS = [('hook', 0.0), ('contest', LINE[1][0] - 0.1), ('theorem', LINE[2][0] - 0.1), ('impossible', LINE[3][0] - 0.1),
        ('didnt', LINE[4][0] - 0.1), ('months', LINE[5][0] - 0.06), ('didit', LINE[6][0] - 0.1), ('teacher', LINE[7][0] - 0.1),
        ('blewup', LINE[8][0] - 0.1), ('keys', T['keys'] - 0.4), ('journal', LINE[9][0] - 0.1), ('notmath', LINE[10][0] - 0.1),
        ('cta', LINE[11][0] - 0.3)]
START = dict(CUTS)
SET_OF = {'hook': 'A', 'contest': 'A', 'theorem': 'D', 'impossible': 'D', 'didnt': 'A', 'months': 'B', 'didit': 'B', 'teacher': 'A',
          'blewup': 'C', 'keys': 'E', 'journal': 'A', 'notmath': 'A', 'cta': 'A'}


def shot_at(t):
    return max((c for c in CUTS if c[1] <= t), key=lambda c: c[1])[0]
