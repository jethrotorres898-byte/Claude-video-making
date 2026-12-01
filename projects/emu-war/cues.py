"""Timing for "Australia went to war with emus... and lost": the narration's word times (words.json from voice.py),
the moments the picture and the sound hang on, and the shot cuts. Shared by edit.py and sound.py."""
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
    'australia0': at('australia', 0), 'army0': at('army', 0), 'fight0': at('fight', 0), 'emus0': at('emus', 0), 'and0': at('and', 0),
    'emus0b': at('emus', 0, 2), 'won': at('won'), 'won_e': at('won', end=True),
    # 1: the soldier settlers
    'see': at('see'), 'world1': at('world', 1), 'one1_e': at('one', 1, end=True), 'veterans': at('veterans'), 'farmland': at('farmland'),
    'grow': at('grow'), 'wheat': at('wheat'),
    # 2: the emus arrive
    'twenty': at('twenty'), 'thousand2': at('thousand', 2), 'emus2': at('emus', 2), 'showed': at('showed'), 'up2': at('up', 2), 'ate': at('ate'),
    'crops': at('crops'), 'wrecked': at('wrecked'), 'fences': at('fences'), 'fences_e': at('fences', end=True),
    # 3: the farmers ask
    'farmers': at('farmers'), 'many': at('many'), 'exsoldiers': at('exsoldiers'), 'asked': at('asked'), 'machine3': at('machine', 3),
    'guns3': at('guns', 3),
    # 4: what the army sent
    'army4': at('army', 4), 'major4': at('major', 4), 'two4': at('two', 4, 1), 'soldiers4': at('soldiers', 4), 'two4b': at('two', 4, 2),
    'machine4': at('machine', 4), 'guns4': at('guns', 4), 'ten': at('ten'), 'thousand4': at('thousand', 4), 'bullets4': at('bullets', 4),
    'bullets4_e': at('bullets', 4, end=True),
    # 5: they split up
    'emus5': at('emus', 5), 'split': at('split'), 'small': at('small'), 'groups': at('groups'), 'ran': at('ran'),
    # 6: the ambush at the dam
    'planned': at('planned'), 'ambush': at('ambush'), 'dam': at('dam'), 'gun6': at('gun', 6), 'jammed': at('jammed'), 'after6': at('after', 6),
    'twelve': at('twelve'), 'birds6': at('birds', 6),
    # 7: the truck
    'put': at('put'), 'gun7': at('gun', 7), 'truck7': at('truck', 7, 1), 'but7': at('but', 7), 'truck7b': at('truck', 7, 2), 'couldnt': at('couldnt'),
    'catch': at('catch'), 'them7': at('them', 7),
    # 8: retreat
    'after8': at('after', 8), 'week': at('week'), 'army8': at('army', 8), 'gave8': at('gave', 8), 'up8': at('up', 8),
    # 9: round two
    'came': at('came'), 'back9': at('back', 9), 'round': at('round'), 'two9': at('two', 9), 'got': at('got'), 'called': at('called'),
    'off': at('off'), 'again': at('again'),
    # 10: the major's verdict
    'major10': at('major', 10), 'said': at('said'), 'soldiers10': at('soldiers', 10), 'take': at('take'), 'bullets10': at('bullets', 10),
    'like': at('like'), 'these': at('these'), 'birds10': at('birds', 10), 'face': at('face'), 'any': at('any'), 'army10': at('army', 10),
    'world10': at('world', 10), 'world10_e': at('world', 10, end=True),
    # 11: call to action
    'tag': at('tag'), 'friend': at('friend'), 'lose': at('lose'), 'fight11': at('fight', 11), 'emu': at('emu'),
}
CUTS = [('hook', 0.0), ('farm', LINE[1][0] - 0.3), ('invade', LINE[2][0] - 0.06), ('ask', LINE[3][0] - 0.06), ('army', LINE[4][0] - 0.06),
        ('scatter', T['bullets4_e'] + 0.05), ('dam', LINE[6][0] - 0.06), ('truck', LINE[7][0] - 0.06), ('retreat', LINE[8][0] - 0.06),
        ('round2', LINE[9][0] - 0.06), ('quote', LINE[10][0] - 0.06), ('cta', LINE[11][0] - 0.3)]
START = dict(CUTS)
