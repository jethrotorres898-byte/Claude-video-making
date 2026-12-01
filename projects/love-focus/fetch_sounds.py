"""Gathers the recordings listed in SOUNDS.md into sfx/ (not committed: the licenses don't allow sharing the raw
files). Mixkit files the other school videos already downloaded are copied from their sfx/ folders, the romantic
music is downloaded from Mixkit, and the three Pixabay effects the creator picked are copied from their Downloads
folder (pass another folder with --mine if they've moved).
Usage: python fetch_sounds.py [--mine <folder with the creator's Pixabay files>]"""
import os
import shutil
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
SFX = 'https://assets.mixkit.co/active_storage/sfx/{0}/{0}.wav'
SFX_MP3 = 'https://assets.mixkit.co/active_storage/sfx/{0}/{0}-preview.mp3'
FILES = {
    # new for this video
    'romantic.mp3': 'https://assets.mixkit.co/music/659/659.mp3',
    # Zaxschool's music and sounds shared with projects/all-nighter and projects/late-genius
    'music.mp3': 'https://assets.mixkit.co/music/9/9.mp3',
    'school_voices.mp3': SFX_MP3.format(2254), 'buzzer.wav': SFX.format(948), 'chalk_writing.wav': SFX.format(2366),
    'chalk_line.wav': SFX.format(2372), 'pencil_fast.wav': SFX.format(3196), 'whoosh_air.wav': SFX.format(1489),
    'whoosh_fast.wav': SFX.format(1490), 'sparkle.wav': SFX.format(871), 'sparkle_whoosh.wav': SFX.format(2350),
    'bubble_pop.wav': SFX.format(2357), 'pop_click.wav': SFX.format(2364), 'record_scratch.wav': SFX.format(702),
    'drum_impact.wav': SFX.format(563), 'falling_whistle.wav': SFX.format(395), 'paper_slide.wav': SFX.format(1530),
    'scanner_beeps.wav': SFX.format(1073),
}
# The creator's own picks from Pixabay (Pixabay Content License): name in sfx/ -> file name as downloaded
MINE = {
    'heartbeat.mp3': 'dragon-studio-heartbeat-sound-372448.mp3',
    'wow.mp3': 'ejah_music-anime-wow-sound-effect-359837.mp3',
    'laugh.mp3': 'lagzjackson-funny-laughing-sound-effect-205565.mp3',
}
SHARED = [os.path.join(HERE, '..', p, 'sfx') for p in ('late-genius', 'all-nighter')]

if __name__ == '__main__':
    mine = sys.argv[sys.argv.index('--mine') + 1] if '--mine' in sys.argv else os.path.join(os.path.expanduser('~'), 'Downloads')
    out = os.path.join(HERE, 'sfx')
    os.makedirs(out, exist_ok=True)
    total = 0
    for name, url in FILES.items():
        path = os.path.join(out, name)
        if not os.path.exists(path):
            src = next((os.path.join(d, name) for d in SHARED if os.path.exists(os.path.join(d, name))), None)
            if src:
                shutil.copyfile(src, path)
            else:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(path, 'wb') as f:
                    f.write(r.read())
        total += os.path.getsize(path)
        print(f'{name:<24} {os.path.getsize(path):>10,} bytes')
    for name, src in MINE.items():
        path = os.path.join(out, name)
        if not os.path.exists(path):
            shutil.copyfile(os.path.join(mine, src), path)
        total += os.path.getsize(path)
        print(f'{name:<24} {os.path.getsize(path):>10,} bytes  (Pixabay, {src})')
    print(f'{len(FILES) + len(MINE)} files, {total / 1e6:.1f} MB in {out}')
