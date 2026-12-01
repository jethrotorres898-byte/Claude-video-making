"""Gathers the recordings listed in SOUNDS.md into sfx/ (not committed: the licenses don't allow sharing the raw
files). New Mixkit files are downloaded; Mixkit files other projects already have are copied from their sfx/ folders.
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
    'farm.wav': SFX.format(7), 'horse_walk.wav': SFX.format(78), 'horse_snort.wav': SFX.format(80), 'power_up.wav': SFX.format(2602),
    'static.wav': SFX.format(1447), 'knock.wav': SFX.format(197),
    # shared with projects/love-focus, projects/eiffel-con, projects/emu-war and projects/mincemeat
    'school_voices.mp3': SFX_MP3.format(2254), 'chalk_writing.wav': SFX.format(2366), 'chalk_line.wav': SFX.format(2372),
    'coin.wav': SFX.format(1999), 'money_bag.wav': SFX.format(1989), 'sad_trombone.wav': SFX.format(472), 'fanfare.wav': SFX.format(2293),
    'bell_ding.wav': SFX.format(586), 'stamp.wav': SFX.format(2151), 'typewriter.mp3': SFX_MP3.format(1372), 'drum_impact.wav': SFX.format(563),
    'sparkle.wav': SFX.format(871), 'bubble_pop.wav': SFX.format(2357), 'pop_click.wav': SFX.format(2364), 'paper_slide.wav': SFX.format(1530),
    'whoosh_air.wav': SFX.format(1489), 'whoosh_fast.wav': SFX.format(1490), 'record_scratch.wav': SFX.format(702),
}
SHARED = [os.path.join(HERE, '..', p, 'sfx') for p in ('love-focus', 'late-genius', 'eiffel-con', 'emu-war', 'mincemeat')]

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
            else:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(path, 'wb') as f:
                    f.write(r.read())
        total += os.path.getsize(path)
        print(f'{name:<24} {os.path.getsize(path):>10,} bytes')
    print(f'{len(FILES)} files, {total / 1e6:.1f} MB in {out}')
