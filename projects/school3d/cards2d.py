"""Paints the 2D cast (lib/toon2d.py) for the sample shots and writes cards.json for sample2d.py, which stands each
picture in the 3D school as a card facing the camera.
Usage: python cards2d.py <out_dir>"""
import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import toon2d as T  # noqa: E402

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
LOOKS = {'jax': (T.JAX, 1.50), 'maya': (T.MAYA, 1.47), 'teacher': (T.TEACHER, 1.70), 'kid1': (T.KID1, 1.55), 'kid2': (T.KID2, 1.45)}
SEAT = 0.47    # chair seat height (m)

SHOTS = {
    '1_outside': dict(cam=((0.9, -15.4, 1.05), (-0.2, -3.0, 3.3), 26, 4.0, 5.3), light=(0.55, 0.8), areas=['Exterior'], cast=[
        ('jax', (-0.55, -10.2), dict(legs='walk', arm_l='wave', arm_r='swing_f', turn=0.2), dict(mouth='grin', brows=(0.4, 0.0))),
        ('maya', (0.75, -9.6), dict(legs='walk', arm_l='swing_b', arm_r='swing_f', turn=-0.35), dict(mouth='smile', brows=(0.2, 0.0))),
    ]),
    '2_hallway': dict(cam=((-17.4, 9.55, 1.32), (-20.0, 11.15, 1.18), 30, 2.8, 3.1), light=(-0.3, 0.95), areas=['hallway'], cast=[
        ('jax', (-20.6, 10.75), dict(arm_l='up', arm_r='up', turn=0.25), dict(eyes='wide', mouth='shock', brows=(1.0, 0.5), sweat=True)),
        ('maya', (-19.3, 11.05), dict(arm_l='think', arm_r='hip', turn=-0.45, tilt=-8), dict(eyes='happy', mouth='grin', brows=(0.4, 0.4), blush=True)),
        ('kid1', (-12.5, 10.3), dict(legs='walk', arm_l='swing_f', arm_r='swing_b', turn=0.4), dict(mouth='smile')),
        ('kid2', (-9.5, 11.2), dict(arm_l='hold', arm_r='down', turn=-0.3), dict(mouth='open', brows=(0.3, 0.0))),
    ]),
    '3_classroom': dict(cam=((-29.5, 8.0, 1.6), (-23.5, 3.0, 1.2), 22, 4.0, 4.6), light=(-0.5, 0.85), areas=['class101', 'hallway'], cast=[
        ('teacher', (-23.0, 4.4), dict(arm_l='point', arm_r='down', turn=0.45), dict(mouth='open', brows=(0.5, 0.0))),
        ('jax', (-26.15, 4.25), dict(legs='sit', arm_l='think', arm_r='desk', turn=-0.35, tilt=-8), dict(mouth='flat', brows=(0.7, -0.8), look=(-0.4, 0.2))),
        ('maya', (-26.15, 5.6), dict(legs='sit', arm_l='desk', arm_r='up', turn=-0.3), dict(mouth='grin', brows=(0.5, 0.0))),
        ('kid1', (-27.4, 4.25), dict(legs='sit', arm_l='desk', arm_r='desk', turn=-0.35), dict(mouth='smile')),
        ('kid2', (-26.15, 2.9), dict(legs='sit', arm_l='desk', arm_r='desk', turn=-0.35), dict(eyes='half', mouth='flat')),
    ]),
    '4_cafeteria': dict(cam=((-28.55, 19.75, 1.32), (-28.8, 16.6, 0.95), 28, 3.2, 2.85), light=(-0.3, 0.95), areas=['cafeteria', 'hallway'], cast=[
        ('jax', (-29.12, 16.98), dict(legs='sit', arm_l='desk', arm_r='hold', turn=0.35), dict(mouth='grin', brows=(0.3, 0.0), look=(0.5, 0.0))),
        ('maya', (-28.48, 16.98), dict(legs='sit', arm_l='shrug', arm_r='desk', turn=-0.4), dict(mouth='open', brows=(0.6, 0.3))),
        ('kid1', (-24.6, 16.98), dict(legs='sit', arm_l='desk', arm_r='desk', turn=0.2), dict(mouth='smile')),
        ('kid2', (-25.1, 14.6), dict(legs='walk', arm_l='hold', arm_r='swing_b', turn=0.5), dict(mouth='smile')),
    ]),
    '5_lobby': dict(cam=((0.05, 1.35, 1.32), (0.05, 6.0, 1.08), 27, 2.8, 4.3), light=(-0.4, 0.9), areas=['lobby', 'hallway'], cast=[
        ('jax', (-0.85, 5.3), dict(arm_l='wave', arm_r='down', turn=0.2), dict(mouth='grin', brows=(0.4, 0.0))),
        ('maya', (0.05, 5.55), dict(arm_l='hip', arm_r='hip', turn=0.0), dict(eyes='half', mouth='smirk', brows=(0.3, 0.3))),
        ('teacher', (0.95, 5.75), dict(arm_l='cross', arm_r='cross', turn=-0.2), dict(mouth='smile', brows=(0.2, 0.0))),
    ]),
}

cards = {}
for shot, sd in SHOTS.items():
    cards[shot] = dict(cam=sd['cam'], areas=sd['areas'], cards=[])
    for name, (x, y), pose, face in sd['cast']:
        look, height = LOOKS[name]
        Dm = height / 3.53
        path = os.path.join(out, f'{shot}_{name}.png')
        key = repr((look, pose, face, sd['light']))
        if os.path.exists(path) and os.path.exists(path + '.key') and open(path + '.key').read() == key:
            im = Image.open(path)
            w, h = im.size
            foot = (w / 2, h - 0.35 * 300)       # where Canvas puts the feet
        else:
            img, foot = T.Toon(look).render(pose, face, D=300, light=sd['light'])
            Image.fromarray(img).save(path)
            open(path + '.key', 'w').write(key)
            h, w = img.shape[:2]
        z = (SEAT - (1.3 - 0.42) * Dm) if pose.get('legs') == 'sit' else 0.0
        cards[shot]['cards'].append(dict(name=name, image=path, at=[x, y, z], w=w / 300 * Dm, h=h / 300 * Dm,
                                         foot=[foot[0] / w, foot[1] / h]))
        print('painted', shot, name)
json.dump(cards, open(os.path.join(out, 'cards.json'), 'w'), indent=1)
print('cards ->', os.path.join(out, 'cards.json'))
