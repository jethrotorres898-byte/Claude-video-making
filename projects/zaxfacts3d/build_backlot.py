"""Builds Zaxfacts' back lot, zaxfacts.blend: Zaxfacts' own 3D world, apart from Zaxschool's school and university.
It holds the stock places history stories keep coming back to, each dressed for its era by lib/setkit.py:

- the same office in all five eras (1800s, 1920s, 1940s, 1960s, modern): the kit re-dresses one place for any time;
- a 1920s living room, a 1940s bedroom, a 1960s kitchen, an 1800s classroom;
- streets: 1920s Paris, 1940s London, a 1960s American main street, a modern city;
- the countryside: a 1930s wheat farm, a 1940s army camp.

Marks and cameras go to zaxfacts_marks.json. A video uses these places as they are, or its own sets script asks the kit
for the places it needs (any era, size and dressing) and builds them into the video's own .blend.
Usage: blender --background --python build_backlot.py -- zaxfacts.blend"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import setkit as S  # noqa: E402

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.join(HERE, 'zaxfacts.blend')
kit = S.Kit()
for era in ('1800s', '1920s', '1940s', '1960s', 'modern'):
    kit.room(f'office_{era}', era=era, size=(7.0, 5.5, 3.3), door=('S', 1.8), dress='office')
kit.room('living_1920s', era='1920s', size=(6.5, 5.5, 3.2), door=('S', -2.0), dress='living')
kit.room('bedroom_1940s', era='1940s', size=(5.0, 4.6, 2.9), windows={'E': 1}, door=('S', -1.4), dress='bedroom')
kit.room('kitchen_1960s', era='1960s', size=(5.0, 4.4, 2.7), door=('S', 1.4), dress='kitchen')
kit.room('classroom_1800s', era='1800s', size=(8.0, 7.0, 3.6), door=('S', 2.8), dress='classroom')
kit.street('paris_1920s', era='1920s', style='paris', seed=1)
kit.street('london_1940s', era='1940s', style='london', seed=2)
kit.street('main_1960s', era='1960s', style='main', seed=3)
kit.street('city_modern', era='modern', style='modern', seed=4)
kit.country('farm_1930s', era='1930s', crop='wheat', farm=True, seed=3)
kit.country('camp_1940s', era='1940s', crop='grass', farm=False, camp=True, seed=5)
kit.save(OUT)
