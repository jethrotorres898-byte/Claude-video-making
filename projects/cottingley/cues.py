"""Timing for "Two girls fooled Sherlock Holmes's creator with paper fairies": the narration's word times (words.json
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
    'man': at('man'), 'sherlock': at('sherlock'), 'holmes': at('holmes'), 'fairies0': at('fairies', 0), 'made': at('made'), 'paper': at('paper'),
    'paper_e': at('paper', end=True),
    # 1: the beck
    'y1917': at('1917'), 'little': at('little'), 'frances1': at('frances', 1), 'soaked': at('soaked'), 'stream': at('stream'),
    'excuse': at('excuse'), 'shed': at('shed'), 'playing': at('playing'), 'fairies1': at('fairies', 1),
    # 2: the camera
    'teenage': at('teenage'), 'elsie2': at('elsie', 2), 'borrowed': at('borrowed'), 'dads': at('dads'), 'camera': at('camera'), 'prove': at('prove'),
    # 3: the darkroom and the photo
    'developed': at('developed'), 'photo3': at('photo', 3), 'there3': at('there', 3), 'were3': at('were', 3), 'fairies3': at('fairies', 3),
    'dancing': at('dancing'), 'frances3': at('frances', 3),
    # 4: dad is stumped
    'believe4': at('believe', 4), 'but4': at('but', 4), 'couldnt': at('couldnt'), 'how': at('how'),
    # 5: Conan Doyle
    'three': at('three'), 'later': at('later'), 'photos5': at('photos', 5), 'reached': at('reached'), 'arthur': at('arthur'), 'doyle': at('doyle'),
    'believed': at('believed'),
    # 6: the magazine
    'famous': at('famous'), 'magazine': at('magazine'), 'evidence': at('evidence'), 'fairies6': at('fairies', 6), 'real6': at('real', 6),
    # 7: sixty years
    'secret': at('secret'), 'sixty': at('60'), 'years7': at('years', 7), 'then7': at('then', 7), 'y1983': at('1983'), 'confessed': at('confessed'),
    # 8: the truth
    'fairies8': at('fairies', 8), 'drawings': at('drawings'), 'copied': at('copied'), 'book': at('book'), 'cut': at('cut'), 'held': at('held'),
    'hatpins': at('hatpins'), 'hatpins_e': at('hatpins', end=True),
    # 9: the fifth photo
    'frances9': at('frances', 9), 'swore': at('swore'), 'photo9': at('photo', 9), 'real9': at('real', 9), 'until': at('until'), 'day': at('day'),
    'died': at('died'), 'died_e': at('died', end=True),
    # 10: call to action
    'send': at('send'), 'friend': at('friend'), 'believes': at('believes'),
}
CUTS = [('hook', 0.0), ('beck', LINE[1][0] - 0.06), ('home', T['excuse'] - 0.15), ('camera', LINE[2][0] - 0.06), ('darkroom', LINE[3][0] - 0.06),
        ('photo', T['fairies3'] - 0.12), ('dad', LINE[4][0] - 0.06), ('doyle', LINE[5][0] - 0.06), ('magazine', LINE[6][0] - 0.06),
        ('secret', LINE[7][0] - 0.06), ('reveal', LINE[8][0] - 0.06), ('fifth', LINE[9][0] - 0.06), ('cta', LINE[10][0] - 0.3)]
START = dict(CUTS)
