"""Timing for "Studying can make you dumber": the narration's word times (words.json from voice.py), the moments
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
    'dumber': at('dumber'), 'well': at('well'), 'night1': at('night', 1),
    'harvard': at('harvard'), 'scientists': at('scientists'), 'kept': at('kept'), 'awake': at('awake'),
    'next': at('next'), 'learn': at('learn'), 'pictures': at('pictures'), 'pictures_e': at('pictures', end=True),
    'another': at('another'), 'normal': at('normal'), 'sleep4': at('sleep', 4),
    'later': at('later'), 'even': at('even'), 'nighter6': at('allnighter', 5), 'nineteen': at('nineteen'), 'less6': at('less', 5),
    'some': at('some'), 'forty': at('forty'), 'worse': at('worse'),
    'brain': at('brain', 7), 'hippocampus': at('hippocampus'), 'saves': at('saves'), 'memories': at('memories'), 'lit': at('lit'),
    'save': at('save'), 'laptop': at('laptop'), 'half': at('half'),
    'test': at('test'), 'harder': at('harder'), 'anything': at('anything'), 'stick': at('stick'),
    'never': at('never'), 'sleeps': at('sleeps'), 'nine': at('nine'), 'still': at('still'), 'passes11': at('passes', 10),
    'maybe': at('maybe'), 'something': at('something'), 'something_e': at('something', end=True), 'tag': at('tag'),
}
CUTS = [('hook', 0.0), ('clock', T['well'] - 0.08), ('lab', LINE[2][0] - 0.06), ('slides', LINE[3][0] - 0.06),
        ('rested', LINE[4][0] - 0.06), ('chart', LINE[5][0] - 0.06), ('scan', LINE[7][0] - 0.06), ('laptop', LINE[8][0] - 0.06),
        ('exam', LINE[9][0] - 0.06), ('friend', LINE[10][0] - 0.06), ('twoshot', LINE[11][0] - 0.06), ('cta', LINE[12][0] - 0.1)]
START = dict(CUTS)
