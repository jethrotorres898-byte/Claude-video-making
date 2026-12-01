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
    'door_slam.wav': SFX.format(194), 'door_knock.wav': SFX.format(197), 'paper_crumple.wav': SFX.format(2996),
    'paper_pour.wav': SFX.format(2388), 'applause.wav': SFX.format(500),
    # Jaxvu's music and sounds shared with projects/all-nighter
    'music.mp3': 'https://assets.mixkit.co/music/9/9.mp3',
    'chalk_writing.wav': SFX.format(2366), 'chalk_line.wav': SFX.format(2372), 'pencil_scribble.wav': SFX.format(2369),
    'pencil_fast.wav': SFX.format(3196), 'clock_fast.wav': SFX.format(1063), 'clock_chime.wav': SFX.format(1069),
    'snore.wav': SFX.format(1911), 'birds.wav': SFX.format(17), 'crickets.mp3': SFX_MP3.format(1789),
    'school_voices.mp3': SFX_MP3.format(2254), 'whoosh_air.wav': SFX.format(1489), 'whoosh_fast.wav': SFX.format(1490),
    'sparkle.wav': SFX.format(871), 'bubble_pop.wav': SFX.format(2357), 'pop_click.wav': SFX.format(2364),
    'paper_slide.wav': SFX.format(1530), 'coin.wav': SFX.format(1999), 'drum_impact.wav': SFX.format(563),
    'record_scratch.wav': SFX.format(702), 'falling_whistle.wav': SFX.format(395),
    # shared with projects/eiffel-con
    'stamp.wav': SFX.format(2151),
}
SHARED = [os.path.join(HERE, '..', p, 'sfx') for p in ('all-nighter', 'eiffel-con')]

if __name__ == '__main__':
    out = os.path.join(HERE, 'sfx')
    os.makedirs(out, exist_ok=True)
    total = 0
    for name, url in FILES.items():
        path = os.path.join(out, name)
        if not os.path.exists(path):
            src = next((os.path.join(d, name) for d in SHARED if os.path.exists(os.path.join(d, name))), None)
            if src and not (name == 'music.mp3' and 'eiffel-con' in src):
                shutil.copyfile(src, path)
            else:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(path, 'wb') as f:
                    f.write(r.read())
        total += os.path.getsize(path)
        print(f'{name:<24} {os.path.getsize(path):>10,} bytes')
    print(f'{len(FILES)} files, {total / 1e6:.1f} MB in {out}')
