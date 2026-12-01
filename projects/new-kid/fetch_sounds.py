"""Gathers the recordings listed in SOUNDS.md into sfx/ (not committed: the licenses don't allow sharing the raw
files). New Mixkit files are downloaded. Files the other projects already have (Mixkit sounds and the creator's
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
    'music.mp3': 'https://assets.mixkit.co/music/597/597.mp3',              # "Vertigo", Eugenio Mininni
    # (Mixkit's full-size .wav links now answer 403 for these, so they are its preview mp3s)
    'deep_impact.mp3': SFX_MP3.format(1143), 'big_impact.mp3': SFX_MP3.format(788), 'heart_impact.mp3': SFX_MP3.format(498),
    'riser.mp3': SFX_MP3.format(790), 'swell.mp3': SFX_MP3.format(786), 'room_dark.mp3': SFX_MP3.format(3081),
    'room.mp3': SFX_MP3.format(3080), 'stadium.mp3': SFX_MP3.format(362), 'running.mp3': SFX_MP3.format(1236),
    'siren.mp3': SFX_MP3.format(1655), 'radio.mp3': SFX_MP3.format(1446), 'tick.mp3': SFX_MP3.format(1059),
    'glass_hit.mp3': SFX_MP3.format(677),
    # shared with earlier projects
    'hit_drum.wav': SFX.format(565), 'impact.wav': SFX.format(773), 'dark_sweep.wav': SFX.format(2630),
    'hum.wav': SFX.format(2132), 'footsteps.wav': SFX.format(543), 'camera.wav': SFX.format(1438),
    'paper_slide.wav': SFX.format(1530), 'whoosh_air.wav': SFX.format(1489), 'page_turn.wav': SFX.format(1105),
    'pencil_scribble.wav': SFX.format(2369), 'door_creak.wav': SFX.format(195), 'birds.wav': SFX.format(17),
    'prison_door.wav': SFX.format(201), 'typewriter.mp3': SFX_MP3.format(1372), 'crickets.mp3': SFX_MP3.format(1789),
    'school_voices.mp3': SFX_MP3.format(2254), 'church_bell.mp3': SFX_MP3.format(603),
    'heartbeat.mp3': None,   # the creator's Pixabay pick (projects/love-focus)
}
SHARED = [os.path.join(HERE, '..', p, 'sfx') for p in ('extra-kid', 'eiffel-con', 'cottingley', 'braille-15', 'late-genius',
                                                       'all-nighter', 'love-focus')]

if __name__ == '__main__':
    out = os.path.join(HERE, 'sfx')
    os.makedirs(out, exist_ok=True)
    total, fetched = 0, []
    for name, url in FILES.items():
        path = os.path.join(out, name)
        if not os.path.exists(path):
            src = next((os.path.join(d, name) for d in SHARED if os.path.exists(os.path.join(d, name))), None)
            if src and name != 'music.mp3':
                shutil.copyfile(src, path)
            elif url:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(path, 'wb') as f:
                    f.write(r.read())
                fetched.append(name)
            else:
                raise SystemExit(f'{name}: run projects/love-focus/fetch_sounds.py first (it copies the creator\'s Pixabay files)')
        total += os.path.getsize(path)
        print(f'{name:<24} {os.path.getsize(path):>10,} bytes')
    print(f'{len(FILES)} files, {total / 1e6:.1f} MB in {out}; downloaded: {", ".join(fetched) or "none"}')
