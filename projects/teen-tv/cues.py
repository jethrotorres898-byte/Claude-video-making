"""Timing for "A 14-year-old invented electronic TV while plowing a field": the narration's word times (words.json
from voice.py), the moments the picture and the sound hang on, and the shot cuts. Shared by edit.py and sound.py."""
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
    'fourteen': at('14-year-old'), 'farm': at('farm'), 'electronic': at('electronic'), 'tv0': at('tv', 0), 'plowing0': at('plowing', 0),
    'field': at('field'),
    # 1: ploughing, 1921
    'y1921': at('1921'), 'philo1': at('philo', 1), 'farnsworth': at('farnsworth'), 'back1': at('back', 1), 'forth': at('forth'),
    'row1': at('row', 1, 1), 'row1b': at('row', 1, 2), 'row1b_e': at('row', 1, 2, end=True),
    # 2: the idea
    'thought': at('thought'), 'picture': at('picture'), 'sent': at('sent'), 'way': at('way'), 'line2': at('line', 2, 1), 'line2b': at('line', 2, 2),
    'electricity': at('electricity'), 'electricity_e': at('electricity', end=True),
    # 3: the blackboard
    'drew': at('drew'), 'idea': at('idea'), 'blackboard': at('blackboard'), 'chemistry3': at('chemistry', 3), 'teacher3': at('teacher', 3),
    # 4: the first picture
    'six': at('six'), 'built': at('built'), 'first4': at('first', 4), 'tv4': at('tv', 4), 'straight': at('straight'), 'line4': at('line', 4),
    'then4': at('then', 4), 'dollar': at('dollar'), 'investors': at('investors'),
    # 5: RCA's offer
    'giant': at('giant'), 'rca5': at('rca', 5), 'offered': at('offered'), 'money': at('$100,000'), 'no': at('no'),
    # 6: the court case
    'rca6': at('rca', 6), 'court': at('court'), 'claiming': at('claiming'), 'invented6': at('invented', 6), 'first6': at('first', 6),
    # 7: the teacher to the rescue
    'but7': at('but', 7), 'teacher7': at('teacher', 7), 'rescue': at('rescue'), 'sketch': at('sketch'), 'drawing7': at('drawing', 7),
    'y1922': at('1922'),
    # 8: Philo won
    'philo8': at('philo', 8), 'won': at('won'), 'rca8': at('rca', 8), 'pay': at('pay'), 'invention': at('invention'),
    # 9: call to action
    'send': at('send'), 'friend': at('friend'), 'drawing9': at('drawing', 9), 'class': at('class'),
}
CUTS = [('hook', 0.0), ('field', LINE[1][0] - 0.06), ('rows', T['back1'] - 0.25), ('idea', LINE[2][0] - 0.06), ('board', LINE[3][0] - 0.06),
        ('built', LINE[4][0] - 0.06), ('rca', LINE[5][0] - 0.06), ('court', LINE[6][0] - 0.06), ('rescue', LINE[7][0] - 0.3),
        ('won', LINE[8][0] - 0.06), ('cta', LINE[9][0] - 0.3)]
START = dict(CUTS)
