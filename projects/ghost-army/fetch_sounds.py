"""Gathers the recordings listed in SOUNDS.md into sfx/ (not committed: the licenses don't allow sharing the raw
files). New Mixkit files are downloaded; Mixkit files other projects already have are copied from their sfx/ folders
(the music only from the other Zaxfacts projects, which use the same track).
Usage: python fetch_sounds.py"""
import os
import shutil
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
SFX = 'https://assets.mixkit.co/active_storage/sfx/{0}/{0}.wav'
SFX_MP3 = 'https://assets.mixkit.co/active_storage/sfx/{0}/{0}-preview.mp3'
FILES = {
    # Zaxfacts' music
    'music.mp3': 'https://assets.mixkit.co/music/647/647.mp3',
    # new for this video
    'inflate.wav': SFX.format(2107), 'inflate_quick.wav': SFX.format(3073), 'boing.wav': SFX.format(2894), 'squeak.wav': SFX.format(1013),
    'bike_bell.wav': SFX.format(595), 'bike_ride.wav': SFX.format(1608), 'plane.wav': SFX.format(1579), 'radio_ping.wav': SFX.format(2544),
    'cheer.wav': SFX.format(459), 'ovation.wav': SFX.format(437),
    # shared with other projects
    'tank.wav': SFX.format(2756), 'march.wav': SFX.format(461), 'crickets.mp3': SFX_MP3.format(1789), 'birds.wav': SFX.format(17),
    'clock.wav': SFX.format(1060), 'pencil_scribble.wav': SFX.format(2369), 'camera.wav': SFX.format(1438), 'stamp.wav': SFX.format(2151),
    'gasp.wav': SFX.format(967), 'drum_joke.wav': SFX.format(579), 'fanfare.wav': SFX.format(2293), 'static.wav': SFX.format(1447),
    'horror_swish.wav': SFX.format(1495),
    'drum_impact.wav': SFX.format(563), 'sparkle.wav': SFX.format(871), 'bubble_pop.wav': SFX.format(2357), 'pop_click.wav': SFX.format(2364),
    'paper_slide.wav': SFX.format(1530), 'whoosh_air.wav': SFX.format(1489), 'whoosh_fast.wav': SFX.format(1490),
}
SHARED = [os.path.join(HERE, '..', p, 'sfx') for p in ('cottingley', 'mincemeat', 'emu-war', 'eiffel-con', 'teen-tv', 'late-genius', 'all-nighter',
                                                       'extra-kid', 'love-focus')]
MUSIC_FROM = [os.path.join(HERE, '..', p, 'sfx') for p in ('cottingley', 'mincemeat', 'emu-war', 'eiffel-con')]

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
