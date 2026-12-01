"""Timing for "America fooled the Germans with tanks full of air": the narration's word times (words.json from
voice.py), the moments the picture and the sound hang on, and the shot cuts. Shared by edit.py and sound.py."""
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
    'ww2': at('2', 0), 'america': at('america'), 'fooled': at('fooled'), 'germans': at('germans'), 'tanks0': at('tanks', 0), 'full': at('full'),
    'air': at('air'), 'air_e': at('air', end=True),
    # 1: the Ghost Army
    'secret1': at('secret', 1), 'unit': at('unit'), 'n1100': at('1,100'), 'soldiers1': at('soldiers', 1), 'called': at('called'),
    'ghost': at('ghost'), 'lots': at('lots'), 'artists': at('artists'),
    # 2: the job
    'job': at('job'), 'enemy2': at('enemy', 2), 'huge': at('huge'), 'army2': at('army', 2), 'somewhere': at('somewhere'), 'wasnt': at("wasn't"),
    # 3: pumping them up at night
    'night': at('night'), 'pumped': at('pumped'), 'rubber': at('rubber'), 'tanks3': at('tanks', 3), 'trucks': at('trucks'),
    'airplanes': at('airplanes'),
    # 4: from the sky; 93 pounds
    'sky': at('sky'), 'looked': at('looked'), 'real': at('real'), 'but4': at('but', 4), 'tank4': at('tank', 4), 'weighed': at('weighed'),
    'n93': at('93'), 'pounds': at('pounds'),
    # 5: the speakers
    'giant': at('giant'), 'speakers': at('speakers'), 'blasted': at('blasted'), 'recordings': at('recordings'), 'tanks5': at('tanks', 5),
    'soldiers5': at('soldiers', 5), 'hear': at('hear'), 'n15': at('15'), 'miles': at('miles'), 'away': at('away'),
    # 6: the radio
    'radio': at('radio'), 'operators': at('operators'), 'sent': at('sent'), 'fake': at('fake'), 'messages': at('messages'),
    'enemy6': at('enemy', 6), 'overhear': at('overhear'),
    # 7: the two Frenchmen on bikes
    'once': at('once'), 'frenchmen': at('frenchmen'), 'bikes': at('bikes'), 'saw': at('saw'), 'four': at('four'), 'lift': at('lift'),
    'whole': at('whole'), 'tank7': at('tank', 7), 'so7': at('so', 7), 'soldier7': at('soldier', 7), 'told': at('told'),
    'americans': at('americans'), 'very': at('very'), 'strong': at('strong'), 'strong_e': at('strong', end=True),
    # 8: more than 20 tricks
    'pulled': at('pulled'), 'n20': at('20'), 'tricks': at('tricks'), 'credited': at('credited'), 'saving': at('saving'),
    'thousands': at('thousands'), 'lives': at('lives'),
    # 9: the secret
    'but9': at('but', 9), 'secret9': at('secret', 9), 'quiet': at('quiet'), 'n50': at('50'), 'years': at('years'),
    # 10: the medal
    'y2022': at('2022'), 'finally': at('finally'), 'awarded': at('awarded'), 'gold': at('gold'), 'medal': at('medal'), 'congress': at('congress'),
    # 11: call to action
    'send': at('send'), 'friend': at('friend'), 'fallen': at('fallen'), 'balloon': at('balloon'), 'tank11': at('tank', 11),
}
CUTS = [('hook', 0.0), ('unit', LINE[1][0] - 0.06), ('job', LINE[2][0] - 0.06), ('pump', LINE[3][0] - 0.06), ('sky', LINE[4][0] - 0.06),
        ('scale', T['but4'] - 0.15), ('speakers', LINE[5][0] - 0.06), ('radio', LINE[6][0] - 0.06), ('bikes', LINE[7][0] - 0.2),
        ('tricks', LINE[8][0] - 0.06), ('secret', LINE[9][0] - 0.2), ('medal', LINE[10][0] - 0.06), ('cta', LINE[11][0] - 0.3)]
START = dict(CUTS)
