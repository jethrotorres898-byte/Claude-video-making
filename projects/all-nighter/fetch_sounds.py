"""Downloads the Mixkit recordings listed in SOUNDS.md into sfx/ (not committed: the licenses don't allow
sharing the raw files). Usage: python fetch_sounds.py"""
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
SFX = 'https://assets.mixkit.co/active_storage/sfx/{0}/{0}.wav'
SFX_MP3 = 'https://assets.mixkit.co/active_storage/sfx/{0}/{0}-preview.mp3'
FILES = {
    'music.mp3': 'https://assets.mixkit.co/music/9/9.mp3',
    'pencil_scribble.wav': SFX.format(2369), 'pencil_fast.wav': SFX.format(3196), 'record_scratch.wav': SFX.format(702),
    'clock_fast.wav': SFX.format(1063), 'clock_chime.wav': SFX.format(1069), 'crickets.mp3': SFX_MP3.format(1789),
    'chalk_writing.wav': SFX.format(2366), 'chalk_line.wav': SFX.format(2372), 'camera_click.wav': SFX.format(1133),
    'birds.wav': SFX.format(17), 'sparkle.wav': SFX.format(871), 'bubble_pop.wav': SFX.format(2357),
    'drum_impact.wav': SFX.format(563), 'falling_whistle.wav': SFX.format(395), 'pop_click.wav': SFX.format(2364),
    'scanner_beeps.wav': SFX.format(1073), 'sparkle_whoosh.wav': SFX.format(2350), 'device_fail.wav': SFX.format(2939),
    'typing.wav': SFX.format(2537), 'buzzer.wav': SFX.format(948), 'snore.wav': SFX.format(1911),
    'wall_clock.wav': SFX.format(1060), 'pen_click.wav': SFX.format(2371), 'paper_slide.wav': SFX.format(1530),
    'coin.wav': SFX.format(1999), 'sad_trombone.wav': SFX.format(472), 'whoosh_air.wav': SFX.format(1489),
    'whoosh_fast.wav': SFX.format(1490), 'school_voices.mp3': SFX_MP3.format(2254),
}

if __name__ == '__main__':
    out = os.path.join(HERE, 'sfx')
    os.makedirs(out, exist_ok=True)
    total = 0
    for name, url in FILES.items():
        path = os.path.join(out, name)
        if not os.path.exists(path):
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(path, 'wb') as f:
                f.write(r.read())
        total += os.path.getsize(path)
        print(f'{name:<24} {os.path.getsize(path):>10,} bytes')
    print(f'{len(FILES)} files, {total / 1e6:.1f} MB in {out}')
