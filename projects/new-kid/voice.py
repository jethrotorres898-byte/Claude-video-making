"""Builds the narration track and its word timings: voice.wav (44.1 kHz mono) and words.json.

The narration is one continuous take of the creator's ElevenLabs "Goat Stoner" voice (voice_goat.mp3), read
seriously (Eleven v4, stability 68%, a [serious] tag). The voice
itself is left untouched; only long silent gaps between sentences are shortened to a natural breath, so it keeps a
short-video pace, and a few beats of silence are added where the picture needs a moment (BEATS). Word timings come
from Whisper (small), matched back to the script's words (the numbers included).

With --end, the take's own last line is dropped and a separately recorded take of the script's last line takes its
place (matched to the take's loudness, after a natural breath), so an ending can be rewritten without re-recording.

Usage: python voice.py --take voice_goat.mp3 [--end voice_end.mp3]
"""
import argparse
import difflib
import json
import os
import re
import subprocess

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
# Gaps quieter than QUIET (of the take's 95th-percentile level) and longer than MAX_GAP are shortened to KEEP_GAP,
# a brisk but natural breath between sentences
QUIET, MAX_GAP, KEEP_GAP = 0.06, 0.36, 0.3
# Extra silence (seconds) before a line (its 0-based index) or before a word in a line ((line, word)): a breath before
# the reporter's discovery, after "So he disappeared", before Princeton (a new chapter), before the track meet, before
# the arrest, before "And it still wasn't over", and a long one before his real name
SPEED = 1.0    # the serious read keeps its own pace
BEATS = {3: 0.25, 4: 0.35, 5: 0.55, 8: 0.45, 9: 0.35, 10: 0.6, 11: 0.8}

ap = argparse.ArgumentParser()
ap.add_argument('--take', required=True)
ap.add_argument('--end', help="a separate take of the script's last line, replacing the take's own last line")
ap.add_argument('--whisper', default='small')
a = ap.parse_args()

lines = json.load(open(os.path.join(HERE, 'lines.json'), encoding='utf-8'))


def norm(w):
    return re.sub(r'[^a-z0-9]', '', w.lower())


def frames_rms(x, sr, hop_s=0.01):
    hop = int(hop_s * sr)
    n = len(x) // hop
    return np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12), hop


def trim(x, sr, keep=0.04):
    """Cut leading and trailing silence, keeping `keep` seconds either side of the speech."""
    rms, hop = frames_rms(x, sr)
    on = np.nonzero(rms > 0.03 * np.percentile(rms, 95))[0]
    k = int(keep / 0.01)
    return x[max(0, (on[0] - k) * hop):min(len(x), (on[-1] + k + 1) * hop)]


def tighten(x, sr):
    """Shortens every silent gap longer than MAX_GAP to KEEP_GAP by removing its middle (10 ms crossfades)."""
    rms, hop = frames_rms(x, sr)
    quiet = rms < QUIET * np.percentile(rms, 95)
    out, last, cut = [], 0, 0.0
    k = 0
    while k < len(quiet):
        if quiet[k]:
            j = k
            while j < len(quiet) and quiet[j]:
                j += 1
            dur = (j - k) * 0.01
            if dur > MAX_GAP and k > 0 and j < len(quiet):
                drop = dur - KEEP_GAP
                a0 = (k * hop) + int((KEEP_GAP / 2) * sr)          # keep the first half of the breath...
                a1 = a0 + int(drop * sr)                           # ...and the last half
                fade = int(0.01 * sr)
                seg = x[last:a0].copy()
                tail = x[a1:a1 + fade] * np.linspace(0, 1, fade)
                seg[-fade:] = seg[-fade:] * np.linspace(1, 0, fade) + tail
                out.append(seg)
                last = a1 + fade
                cut += drop
            k = j
        else:
            k += 1
    out.append(x[last:])
    return np.concatenate(out), cut


def align(script, heard, dur):
    """Times for each script word from Whisper's words; unmatched script words share the time between neighbours."""
    sm = difflib.SequenceMatcher(a=[norm(w) for w in script], b=[norm(h[0]) for h in heard], autojunk=False)
    times = [None] * len(script)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            times[blk.a + k] = heard[blk.b + k][1:]
    known = [k for k, v in enumerate(times) if v is not None]
    for k in range(len(script)):
        if times[k] is None:
            lo = max([j for j in known if j < k], default=None)
            hi = min([j for j in known if j > k], default=None)
            t0 = times[lo][1] if lo is not None else 0.0
            t1 = times[hi][0] if hi is not None else dur
            run = [j for j in range(len(script)) if (lo is None or j > lo) and (hi is None or j < hi)]
            step = (t1 - t0) / len(run)
            p = run.index(k)
            times[k] = (t0 + p * step, t0 + (p + 1) * step)
    return times


def transcribe(model, x, sr):
    res = model.transcribe(resample_poly(x, 16000, sr).astype(np.float32), language='en', word_timestamps=True,
                           condition_on_previous_text=False, fp16=False)
    return [(w['word'].strip(), w['start'], w['end']) for s in res['segments'] for w in s['words']]


import whisper  # noqa: E402  (slow import, after the cheap checks)

def load(path):
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', path if os.path.isabs(path) else os.path.join(HERE, path),
                          '-af', f'atempo={SPEED}', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return trim(np.frombuffer(pcm, np.float32).copy(), SR, keep=0.06)


def speech_rms(x):
    rms, _ = frames_rms(x, SR)
    return float(np.sqrt(np.mean(rms[rms > 0.1 * np.percentile(rms, 95)] ** 2)))


model = whisper.load_model(a.whisper)
x = load(a.take)
raw = len(x) / SR
voice, cut = tighten(x, SR)
heard = transcribe(model, voice, SR)
n_take = len(lines) - (1 if a.end else 0)   # the script lines read in the take itself
script = [(w, i) for i, text in enumerate(lines[:n_take]) for w in text.split()]
times = align([w for w, _ in script], heard, len(voice) / SR)
words = [{'w': w, 's': round(s, 3), 'e': round(e, 3), 'line': i} for (w, i), (s, e) in zip(script, times)]
if a.end:
    # Cut the take just after the line before its old ending, then the new last line after a breath
    i = int((words[-1]['e'] + 0.08) * SR)
    fade = int(0.03 * SR)
    voice = voice[:i].copy()
    voice[-fade:] *= np.linspace(1, 0, fade)
    heard = [h for h in heard if h[1] < words[-1]['e'] + 0.04]
    y, _ = tighten(load(a.end), SR)
    y *= speech_rms(voice) / speech_rms(y)
    t0 = len(voice) / SR + KEEP_GAP
    heard_end = transcribe(model, y, SR)
    end_script = lines[-1].split()
    end_times = align(end_script, heard_end, len(y) / SR)
    words += [{'w': w, 's': round(t0 + s, 3), 'e': round(t0 + e, 3), 'line': n_take} for w, (s, e) in zip(end_script, end_times)]
    heard += [(w, s + t0, e + t0) for w, s, e in heard_end]
    voice = np.concatenate([voice, np.zeros(int(KEEP_GAP * SR), np.float32), y])

# Beats: silence inserted between a word and the one before it (midway through the pause, or just before the word
# when there is hardly any pause); later words move along. Latest first, so earlier positions stay put.
spots = []
for key, beat in BEATS.items():
    if isinstance(key, tuple):
        line_i, word = key
        k = next(j for j, w in enumerate(words) if w['line'] == line_i and norm(w['w']) == norm(word))
    else:
        k = next(j for j, w in enumerate(words) if w['line'] == key)
    prev, nxt = words[k - 1], words[k]
    spots.append((max((prev['e'] + nxt['s']) / 2, nxt['s'] - 0.05), beat))
for at_s, beat in sorted(spots, reverse=True):
    i = int(at_s * SR)
    voice = np.concatenate([voice[:i], np.zeros(int(beat * SR), np.float32), voice[i:]])
    for w in words:
        if w['s'] >= at_s:
            w['s'], w['e'] = round(w['s'] + beat, 3), round(w['e'] + beat, 3)

spans = []
for i, text in enumerate(lines):
    ws = [w for w in words if w['line'] == i]
    spans.append({'line': i, 's': ws[0]['s'], 'e': ws[-1]['e'], 'text': text})
print(f'take {raw:.2f}s, silent gaps shortened by {cut:.2f}s, beats {sum(BEATS.values()):.2f}s -> {len(voice) / SR:.2f}s')
print('heard:', ' '.join(h[0] for h in heard))

voice = voice * (0.89 / max(1e-6, float(np.abs(voice).max())))  # peak at -1 dBFS
sf.write(os.path.join(HERE, 'voice.wav'), voice, SR, subtype='PCM_16')
json.dump({'duration': round(len(voice) / SR, 3), 'lines': spans, 'words': words},
          open(os.path.join(HERE, 'words.json'), 'w'), indent=0)
print(f'{len(words)} words, {len(voice) / SR:.2f}s -> voice.wav, words.json')
