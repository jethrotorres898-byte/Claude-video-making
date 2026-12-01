"""Downloads the extra photo-scanned textures the university uses from Poly Haven (CC0: free for any use, no credit
needed). They go into projects/school3d/tex/, the shared texture folder lib/kit3d.py reads from (not committed); the
school's own textures (brick, oak, plaster, tiles, grass, the sky) come from projects/school3d/fetch_assets.py.
Each texture is three 1k maps: colour, normal (OpenGL) and roughness.
Usage: python fetch_assets.py"""
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'school3d', 'tex')
UA = {'User-Agent': 'texture-fetch/1.0'}
TEXTURES = {
    'large_sandstone_blocks': 'the Main Hall and its clock tower (pale stone)',
    'large_red_bricks': 'the library, lecture and dorm buildings',
    'herringbone_parquet': 'the library and the lecture hall stage',
    'dirty_carpet': "the lecture hall's carpet (tinted)",
    'herringbone_pavement': "the quad's paths",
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
