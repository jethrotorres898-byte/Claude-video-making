"""The narration's timings for the picture (edit.py) and the sound (sound.py): words.json from voice.py, or a rough
reading pace when there is no take yet (previews only). cue(line, word) is when a line, or a word in it, starts."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
LINES = json.load(open(os.path.join(HERE, 'lines.json'), encoding='utf-8'))


def norm(w):
    return re.sub(r'[^a-z0-9]', '', w.lower())


def load_words():
    p = os.path.join(HERE, 'words.json')
    if os.path.exists(p):
        return json.load(open(p))
    t, words, spans = 0.4, [], []
    for i, line in enumerate(LINES):
        s0 = t
        for w in line.split():
            d = 0.12 + 0.045 * len(norm(w))
            words.append({'w': w, 's': round(t, 3), 'e': round(t + d, 3), 'line': i})
            t += d + 0.03
            if w.endswith((',', ':')):
                t += 0.15
            elif w.endswith(('...', '.')):
                t += 0.3
        spans.append({'line': i, 's': s0, 'e': t, 'text': line})
        t += 0.25
    return {'duration': round(t + 0.5, 3), 'lines': spans, 'words': words, 'estimated': True}


WJ = load_words()
WORDS, LN = WJ['words'], WJ['lines']
END = LN[-1]['e'] + 1.1   # the video ends a beat after the last word


def cue(line, word=None, k=0):
    """When line `line` starts, or the k-th time its word `word` starts."""
    if word is None:
        return LN[line]['s']
    m = [w for w in WORDS if w['line'] == line and norm(w['w']) == norm(word)]
    return m[min(k, len(m) - 1)]['s']


def cue_end(line, word=None):
    """When line `line` ends, or its word `word` ends."""
    if word is None:
        return LN[line]['e']
    m = [w for w in WORDS if w['line'] == line and norm(w['w']) == norm(word)]
    return m[0]['e']
