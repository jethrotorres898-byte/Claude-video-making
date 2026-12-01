"""Downloads the Mixkit recordings listed in SOUNDS.md into sfx/ (not committed: the licenses don't allow sharing the
raw files). Files the other projects already downloaded are copied from their sfx/ folders.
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
    'outback.mp3': SFX_MP3.format(2495), 'stampede.wav': SFX.format(77), 'munch.wav': SFX.format(2241), 'snap.wav': SFX.format(2945),
    'fanfare.wav': SFX.format(2293), 'march.wav': SFX.format(461), 'truck.wav': SFX.format(1536), 'jam_click.mp3': SFX_MP3.format(1660),
    'bell_ding.wav': SFX.format(586), 'party_trumpet.wav': SFX.format(977),
    # Zaxfacts' music and sounds shared with projects/eiffel-con
    'music.mp3': 'https://assets.mixkit.co/music/647/647.mp3',
    'stamp.wav': SFX.format(2151), 'sad_trombone.wav': SFX.format(472), 'drum_joke.wav': SFX.format(579),
    'whoosh_air.wav': SFX.format(1489), 'whoosh_fast.wav': SFX.format(1490), 'bubble_pop.wav': SFX.format(2357),
    'sparkle.wav': SFX.format(871), 'pop_click.wav': SFX.format(2364), 'drum_impact.wav': SFX.format(563),
    'record_scratch.wav': SFX.format(702), 'falling_whistle.wav': SFX.format(395), 'paper_slide.wav': SFX.format(1530),
}
SHARED = [os.path.join(HERE, '..', p, 'sfx') for p in ('eiffel-con', 'all-nighter')]

if __name__ == '__main__':
    out = os.path.join(HERE, 'sfx')
    os.makedirs(out, exist_ok=True)
    total = 0
    for name, url in FILES.items():
        path = os.path.join(out, name)
        if not os.path.exists(path):
            src = next((os.path.join(d, name) for d in SHARED if os.path.exists(os.path.join(d, name))), None)
            if src and not (name == 'music.mp3' and 'all-nighter' in src):
                shutil.copyfile(src, path)
            else:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(path, 'wb') as f:
                    f.write(r.read())
        total += os.path.getsize(path)
        print(f'{name:<24} {os.path.getsize(path):>10,} bytes')
    print(f'{len(FILES)} files, {total / 1e6:.1f} MB in {out}')
