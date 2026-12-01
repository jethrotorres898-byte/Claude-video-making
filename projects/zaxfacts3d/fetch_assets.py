"""Downloads the extra photo-scanned textures Zaxfacts' back lot (zaxfacts.blend, built with lib/setkit.py) uses from
Poly Haven (CC0: free for any use, no credit needed), into projects/school3d/tex/, the shared texture folder
lib/kit3d.py reads from (not committed). Run projects/school3d/fetch_assets.py and projects/university3d/fetch_assets.py
first (the kit uses some of theirs too).
Usage: python fetch_assets.py"""
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'school3d', 'tex')
UA = {'User-Agent': 'texture-fetch/1.0'}
TEXTURES = {
    'cobblestone_floor_08': 'old streets (1800s, Paris)',
    'dirt': 'country roads, camps',
    'clay_roof_tiles': 'pitched roofs: farmhouses, European houses',
    'dark_wooden_planks': 'old floors (1800s rooms, cabins)',
    'brown_planks_05': 'barns, sheds, wooden house walls',
}
MAPS = {'Diffuse': 'diff', 'nor_gl': 'nor', 'Rough': 'rough'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def main():
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for tid in TEXTURES:
        files = json.loads(get(f'https://api.polyhaven.com/files/{tid}'))
        for key, short in MAPS.items():
            path = os.path.join(OUT, f'{tid}_{short}.jpg')
            if os.path.exists(path):
                continue
            data = get(files[key]['1k']['jpg']['url'])
            open(path, 'wb').write(data)
            total += len(data)
        print('texture', tid)
    print(f'downloaded {total / 1e6:.1f} MB into {os.path.abspath(OUT)}')


if __name__ == '__main__':
    main()
