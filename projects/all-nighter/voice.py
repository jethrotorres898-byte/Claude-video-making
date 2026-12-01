"""Builds the narration track and its word timings: voice.wav (44.1 kHz mono) and words.json.

Two sources:
  --take FILE    one continuous narration (the creator's ElevenLabs take, voice_goat.mp3). The voice itself is
                 left untouched; only long silent gaps between sentences are shortened to a natural breath, so it
                 keeps a short-video pace.
  --kokoro DIR   one Kokoro take per line of lines.json (line_01.wav, ...), each trimmed and joined with short gaps.
Word timings come from Whisper (small), matched back to the script's words (digits like "19 %" included).

Usage: python voice.py --take voice_goat.mp3
       python voice.py --kokoro <dir with line_01.wav ...>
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
# Kokoro mode: pause after each line (seconds), tight, with a beat after the hook, the results and before the CTA
GAPS = [0.24, 0.2, 0.12, 0.14, 0.22, 0.14, 0.26, 0.14, 0.24, 0.16, 0.14, 0.4]
# Take mode: gaps quieter than QUIET (of the take's 95th-percentile level) and longer than MAX_GAP are shortened to
# KEEP_GAP, a brisk but natural breath between sentences
QUIET, MAX_GAP, KEEP_GAP = 0.06, 0.36, 0.3
# Extra silence before some lines (index: seconds): a beat for the sad trombone before the call to action
BEATS = {12: 1.5}

ap = argparse.ArgumentParser()
src = ap.add_mutually_exclusive_group(required=True)
src.add_argument('--take')
src.add_argument('--kokoro')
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

model = whisper.load_model(a.whisper)
words, spans = [], []
if a.take:
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, a.take) if not os.path.isabs(a.take) else a.take,
                          '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = trim(np.frombuffer(pcm, np.float32).copy(), SR, keep=0.06)
    raw = len(x) / SR
    voice, cut = tighten(x, SR)
    heard = transcribe(model, voice, SR)
    script = [(w, i) for i, text in enumerate(lines) for w in text.split()]
    times = align([w for w, _ in script], heard, len(voice) / SR)
    for (w, i), (s, e) in zip(script, times):
        words.append({'w': w, 's': round(s, 3), 'e': round(e, 3), 'line': i})
    # Beats: silence inserted midway between a line and the one before it; later words move along
    for line_i, beat in sorted(BEATS.items(), reverse=True):
        prev = [w for w in words if w['line'] == line_i - 1][-1]
        nxt = [w for w in words if w['line'] == line_i][0]
        at_s = (prev['e'] + nxt['s']) / 2
        k = int(at_s * SR)
        voice = np.concatenate([voice[:k], np.zeros(int(beat * SR), np.float32), voice[k:]])
        for w in words:
            if w['s'] >= at_s:
                w['s'], w['e'] = round(w['s'] + beat, 3), round(w['e'] + beat, 3)
    for i, text in enumerate(lines):
        ws = [w for w in words if w['line'] == i]
        spans.append({'line': i, 's': ws[0]['s'], 'e': ws[-1]['e'], 'text': text})
    print(f'take {raw:.2f}s, silent gaps shortened by {cut:.2f}s -> {len(voice) / SR:.2f}s')
    print('heard:', ' '.join(h[0] for h in heard))
else:
    parts, t = [], 0.0
    for i, text in enumerate(lines):
        x, sr = sf.read(os.path.join(a.kokoro, f'line_{i + 1:02d}.wav'), dtype='float32')
        x = trim(x, sr)
        heard = transcribe(model, x, sr)
        dur = len(x) / sr
        for w, (s, e) in zip(text.split(), align(text.split(), heard, dur)):
            words.append({'w': w, 's': round(t + s, 3), 'e': round(t + e, 3), 'line': i})
        print(f'{i + 1:2d} {dur:5.2f}s heard: {" ".join(h[0] for h in heard)}')
        spans.append({'line': i, 's': round(t, 3), 'e': round(t + dur, 3), 'text': text})
        parts.append(resample_poly(x, SR, sr).astype(np.float32))
        t += dur
        if i < len(GAPS):
            parts.append(np.zeros(int(GAPS[i] * SR), np.float32))
            t += GAPS[i]
    voice = np.concatenate(parts)

voice = voice * (0.89 / max(1e-6, float(np.abs(voice).max())))  # peak at -1 dBFS
sf.write(os.path.join(HERE, 'voice.wav'), voice, SR, subtype='PCM_16')
json.dump({'duration': round(len(voice) / SR, 3), 'lines': spans, 'words': words},
          open(os.path.join(HERE, 'words.json'), 'w'), indent=0)
print(f'{len(words)} words, {len(voice) / SR:.2f}s -> voice.wav, words.json')
