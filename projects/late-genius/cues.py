"""Timing for "Late to class, he solved the unsolvable": the narration's word times (words.json from voice.py), the
moments the picture and the sound hang on, and the shot cuts. Shared by edit.py and sound.py."""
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
    'late0': at('late', 0), 'accidentally': at('accidentally'), 'two0': at('two', 0), 'nobody0': at('nobody'), 'solved0e': at('solved', 0, 2, end=True),
    'george1': at('george', 1), 'berkeley': at('berkeley'),
    'late2': at('late', 2), 'saw': at('saw'), 'board': at('board'), 'homework2': at('homework', 2),
    'harder': at('harder'), 'turned': at('turned'), 'few': at('few'), 'days': at('days'), 'and3': at('and', 3), 'sorry': at('sorry'),
    'throw': at('throw'), 'desk': at('desk'), 'giant': at('giant'), 'pile': at('pile'), 'papers': at('papers'),
    'weeks': at('weeks'), 'eight': at('eight'), 'sunday': at('sunday'), 'banging': at('banging'), 'door': at('door'),
    'those': at('those'), 'famous': at('famous'), 'unsolved6': at('unsolved', 6), 'statistics': at('statistics'),
    'nobody7': at('nobody', 7), 'so7': at('so', 7), 'solved7': at('solved', 7),
    'binder': at('binder'), 'accept': at('accept'), 'phd': at('phd'), 'thesis': at('thesis'),
    'tag': at('tag'), 'late9': at('late', 9), 'smart': at('smart'),
}
CUTS = [('late', 0.0), ('name', LINE[1][0] - 0.06), ('board', LINE[2][0] - 0.06), ('days', LINE[3][0] - 0.06), ('sorry', T['and3'] - 0.06),
        ('pile', LINE[4][0] - 0.06), ('door', T['weeks'] - 0.6), ('reveal', LINE[6][0] - 0.06), ('solved', LINE[7][0] - 0.06),
        ('phd', LINE[8][0] - 0.06), ('cta', LINE[9][0] - 0.12)]
START = dict(CUTS)
