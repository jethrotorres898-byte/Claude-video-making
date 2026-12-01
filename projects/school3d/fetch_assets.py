"""Downloads the photo-scanned textures and the sky the school uses from Poly Haven (CC0: free for any use, no credit
needed) into tex/ (not committed). Each texture comes as three 1k maps: colour, normal (OpenGL) and roughness.
Usage: python fetch_assets.py"""
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'tex')
UA = {'User-Agent': 'texture-fetch/1.0'}
TEXTURES = {
    'brick_4': "the school's red brick",
    'floor_tiles_06': 'checker vinyl tiles: hallways, cafeteria',
    'floor_tiles_02': 'light tiles: classrooms, lab',
    'large_floor_tiles_02': 'grey tiles: bathrooms, kitchen',
    'painted_plaster_wall': 'painted walls',
    'concrete_block_wall': 'painted cinder block (its bumps; the paint colour is ours)',
    'laminate_floor': 'the gym floor',
    'wood_floor': 'library and office floors',
    'plywood': 'desk tops, benches',
    'oak_wood_planks': 'doors, shelves, bleachers',
    'long_white_tiles': 'bathroom walls',
    'concrete_pavement': 'sidewalks, the front steps',
    'clean_asphalt': 'the street, the parking lot, the basketball court',
    'leafy_grass': 'lawns, the sports field',
    'rubberized_track': 'the running track, the playground',
    'tarred_gravel': 'the flat roof',
}
MAPS = {'Diffuse': 'diff', 'nor_gl': 'nor', 'Rough': 'rough'}
SKY = 'kloofendal_48d_partly_cloudy_puresky'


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
    path = os.path.join(OUT, f'{SKY}_2k.hdr')
    if not os.path.exists(path):
        data = get(json.loads(get(f'https://api.polyhaven.com/files/{SKY}'))['hdri']['2k']['hdr']['url'])
        open(path, 'wb').write(data)
        total += len(data)
    print(f'sky {SKY}; downloaded {total / 1e6:.1f} MB into {OUT}')


if __name__ == '__main__':
    main()
