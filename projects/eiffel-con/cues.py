"""Timing for "The man who sold the Eiffel Tower": the narration's word times (words.json from voice.py), the moments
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
    # 1-2: the street
    'y1925': at('1925'), 'sold': at('sold'), 'tower0': at('tower', 0), 'then': at('then'), 'came1': at('came', 1), 'back1': at('back', 1),
    'tried1': at('tried', 1), 'again1': at('again', 1),
    # 3: the newspaper
    'see': at('see'), 'rusting': at('rusting'), 'paris': at('paris'), 'paying': at('paying'), 'fortune': at('fortune'), 'fix': at('fix'),
    # 4: the forger's desk, then the hotel
    'con': at('con'), 'victor': at('victor'), 'faked': at('faked'), 'letters': at('letters'), 'and3': at('and', 3), 'invited': at('invited'),
    'scrap': at('scrap'), 'secret3': at('secret', 3), 'fancy': at('fancy'), 'hotel': at('hotel'),
    # 5: the pitch
    'told': at('told'), 'scrapping': at('scrapping'), 'seven': at('seven'), 'tons': at('tons'), 'iron': at('iron'), 'stay': at('stay'),
    'secret4': at('secret', 4),
    # 6-8: Poisson, the hint and the bribe
    'dealer5': at('dealer', 5), 'andre': at('andré'), 'wanted': at('wanted'), 'badly': at('badly'),
    'hinted': at('hinted'), 'barely': at('barely'), 'paid6': at('paid', 6), 'paid6_e': at('paid', 6, end=True),
    'paid7': at('paid', 7), 'plus': at('plus'), 'bribe7': at('bribe', 7), 'and7': at('and', 7), 'believe': at('believe'),
    # 9-10: the escape, Poisson's shame, the second attempt
    'fled': at('fled'), 'austria': at('austria'), 'cash': at('cash'), 'and8': at('and', 8), 'embarrassed': at('embarrassed'),
    'anyone': at('anyone'), 'anyone_e': at('anyone', end=True),
    'months': at('months'), 'came9': at('came', 9), 'tried9': at('tried', 9), 'again9': at('again', 9), 'this': at('this'),
    'buyer': at('buyer'), 'police': at('police'), 'and9b': at('and', 9, n=2), 'escaped': at('escaped'), 'america': at('america'),
    # 11: Alcatraz and the death certificate
    'alcatraz': at('alcatraz'), 'printing': at('printing'), 'fake': at('fake'), 'and10': at('and', 10), 'certificate': at('certificate'),
    'listed': at('listed'), 'job': at('job'), 'apprentice': at('apprentice'), 'salesman': at('salesman'), 'salesman_e': at('salesman', end=True),
    # 12: call to action
    'tag': at('tag'), 'bought': at('bought'), 'tower11': at('tower', 11),
}
CUTS = [('street', 0.0), ('street2', LINE[1][0] - 0.06), ('paper', LINE[2][0] - 0.06), ('desk', LINE[3][0] - 0.06),
        ('meeting', T['and3'] - 0.06), ('pitch', LINE[4][0] - 0.06), ('poisson', LINE[5][0] - 0.06), ('hint', LINE[6][0] - 0.06),
        ('bribe', LINE[7][0] - 0.06), ('train', LINE[8][0] - 0.06), ('shame', T['and8'] - 0.06), ('again', LINE[9][0] - 0.06),
        ('police', T['this'] - 0.06), ('ship', T['and9b'] - 0.04), ('cell', LINE[10][0] - 0.06), ('cert', T['and10'] - 0.06),
        ('cta', LINE[11][0] - 0.12)]
START = dict(CUTS)
