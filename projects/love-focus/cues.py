"""Timing for "Falling in love makes it harder to focus": the narration's word times (words.json from voice.py), the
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
    # 0: the hook
    'love0': at('love', 0), 'harder': at('harder'), 'focus0': at('focus', 0), 'scientists': at('scientists'), 'tested': at('tested'),
    # 1: the study
    'researchers': at('researchers'), 'leiden': at('leiden'), 'studied': at('studied'), 'fortythree': at('fortythree'),
    'students': at('students'), 'started1': at('started', 1), 'dating1': at('dating', 1),
    # 2: romantic music, a romantic memory
    'played': at('played'), 'romantic2': at('romantic', 2), 'music': at('music'), 'remember': at('remember'), 'moment': at('moment'),
    # 3: the Stroop test
    'focus3': at('focus', 3), 'tests': at('tests'), 'like3': at('like', 3), 'say': at('say'), 'color': at('color'), 'not3': at('not', 3),
    'word3_e': at('word', 3, 2, end=True),
    # 4: "Sounds easy, right?"
    'sounds': at('sounds'), 'easy': at('easy'), 'right': at('right'), 'right_e': at('right', end=True),
    # 5: the result
    'more': at('more'), 'love5': at('love', 5), 'worse': at('worse'), 'ignoring': at('ignoring'), 'distractions': at('distractions'),
    'distractions_e': at('distractions', end=True),
    # 6: why
    'researcher': at('researcher'), 'probably': at('probably'), 'brain': at('brain'), 'spends': at('spends'), 'energy': at('energy'),
    'thinking': at('thinking'), 'person': at('person'),
    # 7: back in class
    'dating7': at('dating', 7), 'suddenly': at('suddenly'), 'cant': at('cant'), 'focus7': at('focus', 7), 'class': at('class'),
    'its7': at('its', 7), 'you7': at('you', 7, 2),
    # 8: call to action
    'know': at('know'), 'hasnt': at('hasnt'), 'dating8': at('dating', 8), 'send': at('send'), 'them8': at('them', 8),
}
CUTS = [('hook', 0.0), ('study', LINE[1][0] - 0.06), ('music', LINE[2][0] - 0.06), ('test', LINE[3][0] - 0.06), ('easy', LINE[4][0] - 0.3),
        ('result', LINE[5][0] - 0.06), ('brain', T['researcher'] - 0.15), ('class', LINE[7][0] - 0.06), ('cta', LINE[8][0] - 0.3)]
START = dict(CUTS)
