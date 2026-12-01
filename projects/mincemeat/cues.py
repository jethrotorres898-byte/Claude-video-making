"""Timing for "A dead man fooled Hitler": the narration's word times (words.json from voice.py), the moments the picture
and the sound hang on, and the shot cuts. Shared by edit.py and sound.py."""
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
    'y1943': at('1943'), 'dead': at('dead'), 'fooled0': at('fooled', 0), 'hitler0': at('hitler', 0), 'hitler0_e': at('hitler', 0, end=True),
    # 1: Sicily, the obvious target
    'allies1': at('allies', 1), 'invade1': at('invade', 1), 'sicily1': at('sicily', 1), 'but1': at('but', 1), 'obvious': at('obvious'),
    'target': at('target'),
    # 2: the plan
    'british': at('british'), 'intelligence': at('intelligence'), 'crazy2': at('crazy', 2), 'plan': at('plan'), 'operation': at('operation'),
    'mincemeat': at('mincemeat'),
    # 3: the body becomes Major Martin
    'body': at('body'), 'homeless': at('homeless'), 'died': at('died'), 'poison': at('poison'), 'turned': at('turned'), 'fake3': at('fake', 3),
    'officer': at('officer'), 'major3': at('major', 3), 'martin': at('martin'),
    # 4: his fake life
    'fiancee': at('fiancée'), 'love4': at('love', 4), 'letters4': at('letters', 4), 'receipt': at('receipt'), 'ring': at('ring'),
    # 5: the briefcase and the secret letters
    'chained': at('chained'), 'briefcase': at('briefcase'), 'secret5': at('secret', 5), 'letters5': at('letters', 5), 'invade5': at('invade', 5),
    'greece5': at('greece', 5),
    # 6: the submarine, the fisherman
    'submarine': at('submarine'), 'dropped': at('dropped'), 'coast': at('coast'), 'spain6': at('spain', 6), 'where': at('where'),
    'fisherman': at('fisherman'), 'found': at('found'),
    # 7: copied and passed on
    'spanish': at('spanish'), 'secretly': at('secretly'), 'copied': at('copied'), 'passed': at('passed'), 'germans': at('germans'),
    # 8: Hitler fell for it
    'hitler8': at('hitler', 8), 'fell': at('fell'), 'he8': at('he', 8), 'moved': at('moved'), 'tank': at('tank'), 'greece8': at('greece', 8),
    # 9: Sicily in 38 days
    'invaded': at('invaded'), 'sicily9': at('sicily', 9), 'took9': at('took', 9), 'thirtyeight': at('thirtyeight'), 'days': at('days'),
    'instead': at('instead'), 'ninety': at('ninety'),
    # 10: his grave
    'buried': at('buried'), 'spain10': at('spain', 10), 'grave': at('grave'), 'real': at('real'), 'name': at('name'), 'glyndwr': at('glyndwr'),
    'michael': at('michael'), 'michael_e': at('michael', end=True),
    # 11: call to action
    'know': at('know'), 'history': at('history'), 'send': at('send'), 'them11': at('them', 11),
}
CUTS = [('hook_sea', 0.0), ('hook_hitler', T['fooled0'] - 0.12), ('obvious', LINE[1][0] - 0.12), ('plan', LINE[2][0] - 0.06),
        ('body', LINE[3][0] - 0.06), ('litter', LINE[4][0] - 0.06), ('brief', LINE[5][0] + 0.3), ('sub', LINE[6][0] - 0.06),
        ('fisher', T['where'] - 0.1), ('copy', LINE[7][0] - 0.06), ('hitler', LINE[8][0] - 0.06), ('tanks', T['he8'] - 0.05),
        ('sicily', LINE[9][0] - 0.06), ('grave', LINE[10][0] - 0.3), ('cta', LINE[11][0] - 0.3)]
START = dict(CUTS)
