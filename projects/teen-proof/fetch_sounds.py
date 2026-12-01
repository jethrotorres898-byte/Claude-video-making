"""Gathers the recordings listed in SOUNDS.md into sfx/ (not committed: the licenses don't allow sharing the raw
files). New Mixkit files are downloaded; Mixkit files other projects already have are copied from their sfx/ folders
(the music only from the other Zaxschool projects, which use the same track).
Usage: python fetch_sounds.py"""
import os
import shutil
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
SFX = 'https://assets.mixkit.co/active_storage/sfx/{0}/{0}.wav'
SFX_MP3 = 'https://assets.mixkit.co/active_storage/sfx/{0}/{0}-preview.mp3'
FILES = {
    # Zaxschool's music
    'music.mp3': 'https://assets.mixkit.co/music/9/9.mp3',
    # new for this video
    'keys.wav': SFX.format(1558), 'press.wav': SFX.format(432), 'crumple_long.wav': SFX.format(2387), 'paper_trash.wav': SFX.format(2381),
    # shared with other projects
    'school_voices.mp3': SFX_MP3.format(2254), 'chalk_writing.wav': SFX.format(2366), 'chalk_line.wav': SFX.format(2372),
    'paper_crumple.wav': SFX.format(2996), 'paper_pour.wav': SFX.format(2388), 'pencil_scribble.wav': SFX.format(2369),
    'clock_fast.wav': SFX.format(1063), 'applause.wav': SFX.format(500), 'crickets.mp3': SFX_MP3.format(1789), 'page_turn.wav': SFX.format(1105),
    'coin.wav': SFX.format(1999), 'stamp.wav': SFX.format(2151), 'bell_ding.wav': SFX.format(586), 'gasp.wav': SFX.format(967),
    'drum_joke.wav': SFX.format(579), 'fanfare.wav': SFX.format(2293), 'cheer.wav': SFX.format(459), 'ovation.wav': SFX.format(437),
    'record_scratch.wav': SFX.format(702), 'drum_impact.wav': SFX.format(563), 'sparkle.wav': SFX.format(871), 'bubble_pop.wav': SFX.format(2357),
    'pop_click.wav': SFX.format(2364), 'paper_slide.wav': SFX.format(1530), 'whoosh_air.wav': SFX.format(1489), 'whoosh_fast.wav': SFX.format(1490),
}
SHARED = [os.path.join(HERE, '..', p, 'sfx') for p in ('ghost-army', 'teen-tv', 'late-genius', 'all-nighter', 'love-focus', 'cottingley', 'mincemeat',
                                                       'emu-war', 'eiffel-con', 'extra-kid')]
MUSIC_FROM = [os.path.join(HERE, '..', p, 'sfx') for p in ('teen-tv', 'late-genius', 'love-focus', 'all-nighter')]

if __name__ == '__main__':
    out = os.path.join(HERE, 'sfx')
    os.makedirs(out, exist_ok=True)
    total = 0
    for name, url in FILES.items():
        path = os.path.join(out, name)
        if not os.path.exists(path):
            src = next((os.path.join(d, name) for d in (MUSIC_FROM if name == 'music.mp3' else SHARED) if os.path.exists(os.path.join(d, name))),
                       None)
            if src:
                shutil.copyfile(src, path)
            else:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(path, 'wb') as f:
                    f.write(r.read())
                print(f'downloaded {name} <- {url}')
        total += os.path.getsize(path)
        print(f'{name:<24} {os.path.getsize(path):>10,} bytes')
    print(f'{len(FILES)} files, {total / 1e6:.1f} MB in {out}')
