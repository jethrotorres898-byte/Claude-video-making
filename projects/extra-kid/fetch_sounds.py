"""Gathers the recordings listed in SOUNDS.md into sfx/ (not committed: the licenses don't allow sharing the raw
files). New Mixkit files are downloaded; files the other projects already have (Mixkit sounds and the creator's
Pixabay heartbeat) are copied from their sfx/ folders.
Usage: python fetch_sounds.py"""
import os
import shutil
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
SFX = 'https://assets.mixkit.co/active_storage/sfx/{0}/{0}.wav'
SFX_MP3 = 'https://assets.mixkit.co/active_storage/sfx/{0}/{0}-preview.mp3'
FILES = {
    # new for this video
    'music.mp3': 'https://assets.mixkit.co/music/671/671.mp3',
    'horror_ambience.wav': SFX.format(2482), 'impact.wav': SFX.format(773), 'hit_drum.wav': SFX.format(565),
    'horror_swish.wav': SFX.format(1495), 'dark_sweep.wav': SFX.format(2630), 'footsteps.wav': SFX.format(543),
    'whispers.wav': SFX.format(302), 'hum.wav': SFX.format(2132),
    # shared with projects/mincemeat, projects/love-focus and projects/late-genius
    'camera.wav': SFX.format(1438), 'paper_slide.wav': SFX.format(1530), 'whoosh_air.wav': SFX.format(1489),
    'whoosh_fast.wav': SFX.format(1490), 'bubble_pop.wav': SFX.format(2357), 'pop_click.wav': SFX.format(2364),
    'school_voices.mp3': SFX_MP3.format(2254),
    'heartbeat.mp3': None,   # the creator's Pixabay pick (projects/love-focus)
}
SHARED = [os.path.join(HERE, '..', p, 'sfx') for p in ('mincemeat', 'love-focus', 'late-genius')]

if __name__ == '__main__':
    out = os.path.join(HERE, 'sfx')
    os.makedirs(out, exist_ok=True)
    total = 0
    for name, url in FILES.items():
        path = os.path.join(out, name)
        if not os.path.exists(path):
            src = next((os.path.join(d, name) for d in SHARED if os.path.exists(os.path.join(d, name))), None)
            if src and name != 'music.mp3':
                shutil.copyfile(src, path)
            elif url:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(path, 'wb') as f:
                    f.write(r.read())
            else:
                raise SystemExit(f'{name}: run projects/love-focus/fetch_sounds.py first (it copies the creator\'s Pixabay files)')
        total += os.path.getsize(path)
        print(f'{name:<24} {os.path.getsize(path):>10,} bytes')
    print(f'{len(FILES)} files, {total / 1e6:.1f} MB in {out}')
