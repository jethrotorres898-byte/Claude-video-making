"""Gathers the recordings listed in SOUNDS.md into sfx/ (not committed: the licenses don't allow sharing the raw
files). New Mixkit files are downloaded; Mixkit files the other Zaxfacts projects already have are copied from their
sfx/ folders.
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
    'beck.wav': SFX.format(61), 'fairy_glitter.wav': SFX.format(867), 'fairy_glow.wav': SFX.format(870), 'harp.wav': SFX.format(2628),
    'scissors.wav': SFX.format(2378), 'clock.wav': SFX.format(1060), 'drip.wav': SFX.format(1879), 'pour.wav': SFX.format(1318),
    'giggle.wav': SFX.format(431), 'door_creak.wav': SFX.format(195), 'page_turn.wav': SFX.format(1105), 'magazine.wav': SFX.format(1100),
    'gasp.wav': SFX.format(967), 'mystery.wav': SFX.format(581),
    # shared with projects/mincemeat, projects/eiffel-con and projects/emu-war
    'camera.wav': SFX.format(1438), 'splash.wav': SFX.format(1198), 'typewriter.mp3': SFX_MP3.format(1372), 'newspaper.wav': SFX.format(1097),
    'clarinet_suspense.wav': SFX.format(742), 'record_scratch.wav': SFX.format(702), 'stamp.wav': SFX.format(2151),
    'drum_impact.wav': SFX.format(563), 'sparkle.wav': SFX.format(871), 'bubble_pop.wav': SFX.format(2357), 'pop_click.wav': SFX.format(2364),
    'paper_slide.wav': SFX.format(1530), 'whoosh_air.wav': SFX.format(1489), 'whoosh_fast.wav': SFX.format(1490),
}
SHARED = [os.path.join(HERE, '..', p, 'sfx') for p in ('mincemeat', 'eiffel-con', 'emu-war')]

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
