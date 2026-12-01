"""Downloads the Mixkit recordings listed in SOUNDS.md into sfx/ (not committed: the licenses don't allow sharing the
raw files). Files the other Zaxfacts projects already downloaded are copied from their sfx/ folders.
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
    'sea_night.wav': SFX.format(1196), 'sea_birds.wav': SFX.format(1185), 'splash.wav': SFX.format(1198),
    'submarine.wav': SFX.format(783), 'tank.wav': SFX.format(2756), 'camera.wav': SFX.format(1438),
    # Zaxfacts' music and sounds shared with projects/eiffel-con and projects/emu-war
    'music.mp3': 'https://assets.mixkit.co/music/647/647.mp3',
    'clarinet_suspense.wav': SFX.format(742), 'typewriter.mp3': SFX_MP3.format(1372), 'typewriter_bell.wav': SFX.format(1368),
    'stamp.wav': SFX.format(2151), 'paper_slide.wav': SFX.format(1530), 'drum_impact.wav': SFX.format(563),
    'church_bell.mp3': SFX_MP3.format(603), 'sad_trombone.wav': SFX.format(472), 'drum_joke.wav': SFX.format(579),
    'march.wav': SFX.format(461), 'fanfare.wav': SFX.format(2293), 'whoosh_air.wav': SFX.format(1489), 'whoosh_fast.wav': SFX.format(1490),
    'sparkle.wav': SFX.format(871), 'bubble_pop.wav': SFX.format(2357), 'pop_click.wav': SFX.format(2364),
    'record_scratch.wav': SFX.format(702),
}
SHARED = [os.path.join(HERE, '..', p, 'sfx') for p in ('emu-war', 'eiffel-con')]

if __name__ == '__main__':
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
    print(f'{len(FILES)} files, {total / 1e6:.1f} MB in {out}')
