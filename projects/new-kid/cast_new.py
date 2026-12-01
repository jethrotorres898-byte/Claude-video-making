"""This video's people, added to lib/cast3d.py's recipes (all built in the retro style the user picked, each with
their own body shape). James Hogue appears in five outfits, one per chapter of his life; he is a grown man in a
teenager's clothes, and a little stubble gives him away to the viewer."""
import cast3d

HOGUE = dict(body='adult', tall=0.98, skin='#eac3a0', brow='#2e2118', mouth='#6a2c2c', hair=dict(style='short', color='#3a2a1e'),
             face=dict(stubble='#cdb39c'), expr='neutral', shape=dict(chest=(0.92, 0.96), pill=True, build='normal'),
             bottom=dict(kind='jeans', color='#2f4a72'), shoes=dict(kind='sneaker', color='#f2f0ea', accent='#b5332e'))


def hogue(top, **kw):
    d = dict(HOGUE, top=top, name='James Hogue', role='the impostor')
    d.update(kw)
    return d


cast3d.CAST.update({
    'hogue_hs': hogue(dict(kind='hoodie', color='#7a828e')),                                   # "Jay Huntsman", 1985
    'hogue_run': hogue(dict(kind='tee', color='#e9e6de', stripe='#b5332e'),
                       bottom=dict(kind='shorts', color='#22324f')),                             # racing at Stanford
    'hogue_pu': hogue(dict(kind='cardigan', color='#c9a46a', inner='#f2efe7')),                 # "Alexi Santana", 1988
    'hogue_track': hogue(dict(kind='tee', color='#e07a1f', stripe='#1b1b1b'),
                         bottom=dict(kind='shorts', color='#1b1b1b')),                           # Princeton track
    'hogue_jail': hogue(dict(kind='coveralls', color='#e8742a', patch='#f4f1ea'),
                        bottom=dict(kind='coveralls', color='#e8742a')),                         # the Utah prison
    'hogue_hv': hogue(dict(kind='shirt', color='#d9dfe6', tie='#4a3a2a')),                       # the Harvard museum
    'reporter': dict(name='the reporter', role='reporter', body='adult', tall=1.02, skin='#f0cfb2', brow='#7a5a38',
                     mouth='#6a2c2c', hair=dict(style='short', color='#a07848'), face=dict(glasses='round', frame='#2a2a2a'),
                     expr='serious', top=dict(kind='shirt', color='#bcd3ea', tie='#7a2633'),
                     bottom=dict(kind='slacks', color='#5a5f6a'), shoes=dict(kind='dress', color='#3a2a20'),
                     shape=dict(chest=(0.9, 0.92), pill=True, build='normal')),
    'cop2': dict(name='Officer', role='police', body='adult', tall=1.05, wide=1.05, skin='#f1d0b4', brow='#4a3020', mouth='#6a2c2c',
                 hair=dict(style='buzz', color='#4a3020'), hat=dict(kind='police', color='#1d2b49', badge='#e0b340'), expr='serious',
                 top=dict(kind='police', color='#2a3d66', badge='#e0b340'), bottom=dict(kind='slacks', color='#1d2b49'),
                 shoes=dict(kind='boot', color='#141414'), shape=dict(chest=(1.45, 1.08), hem=(0.95, 0.9), shoulders=1.2, build='broad')),
    'yale': dict(cast3d.CAST['priya'], name='the Yale runner', top=dict(kind='track', color='#1f3f8a', trim='#f4f1ea')),
    'runner1': dict(cast3d.CAST['kenji'], name='a runner', top=dict(kind='tee', color='#f1eee6', stripe='#2c6db5'),
                    face=dict(), hair=dict(style='short', color='#15110f'), bottom=dict(kind='shorts', color='#2c3550'),
                    shoes=dict(kind='sneaker', color='#f2f0ea', accent='#2c6db5'), expr='serious'),
    'runner2': dict(cast3d.CAST['brock'], name='a runner', top=dict(kind='tee', color='#f1eee6', stripe='#3f8a4f'),
                    bottom=dict(kind='shorts', color='#2f3a2a'), shoes=dict(kind='sneaker', color='#f2f0ea', accent='#3f8a4f'),
                    expr='serious'),
})

# The crowd at the Stanford race, 1985: parents, coaches and kids along the rope (they stand still in the background,
# drawn by bg.py, not animated)
MAN = dict(chest=(0.95, 0.98), pill=True, build='normal')
WOMAN = dict(chest=(1.12, 0.98), hem=(1.25, 0.98), waist=0.64, shoulders=0.88, build='normal')
cast3d.CAST.update({
    'fan1': dict(name='a fan', role='parent', body='adult', tall=1.0, skin='#e9bf9c', brow='#3a2a1e', mouth='#6a2c2c',
                 hair=dict(style='short', color='#3a2a1e'), hat=dict(kind='cap', color='#8c1c22'), expr='neutral',
                 top=dict(kind='track', color='#2a3f6a', trim='#e8e4da'), bottom=dict(kind='jeans', color='#3a4f78'),
                 shoes=dict(kind='sneaker', color='#e8e4da', accent='#2a3f6a'), shape=MAN),
    'fan2': dict(name='a fan', role='parent', body='adult', tall=0.94, skin='#f0cfb2', brow='#6a4a2a', mouth='#7a3a3a',
                 hair=dict(style='bob', color='#8a5a2a'), face=dict(lashes=True), expr='smile',
                 top=dict(kind='cardigan', color='#b8433a', inner='#f2ede2'), bottom=dict(kind='slacks', color='#4a4a55'),
                 shoes=dict(kind='dress', color='#3a2a20'), shape=WOMAN),
    'fan3': dict(name='a fan', role='coach', body='adult', tall=1.04, wide=1.08, skin='#c08a62', brow='#1c1410', mouth='#5a2626',
                 hair=dict(style='buzz', color='#1c1410'), face=dict(mustache='#1c1410'), expr='serious',
                 top=dict(kind='track', color='#8c1c22', trim='#f1ece0'), bottom=dict(kind='sweats', color='#2a2a30'),
                 shoes=dict(kind='sneaker', color='#f2f0ea', accent='#8c1c22'),
                 shape=dict(chest=(1.3, 1.12), hem=(1.2, 1.1), belly=1.15, build='chunky')),
    'fan4': dict(name='a fan', role='student', body='kid', tall=1.02, skin='#f2d2b6', brow='#a07a48', mouth='#7a3a3a',
                 hair=dict(style='ponytail', color='#b08850', band='#8c1c22'), face=dict(lashes=True), expr='smile',
                 top=dict(kind='hoodie', color='#c9c3b6'), bottom=dict(kind='jeans', color='#3c5a8a'),
                 shoes=dict(kind='sneaker', color='#f4f1ea', accent='#8c1c22'), shape=WOMAN),
    'fan5': dict(name='a fan', role='parent', body='adult', tall=0.98, skin='#7b4a2f', brow='#1c1410', mouth='#4e2020',
                 hair=dict(style='short', color='#1c1410'), face=dict(glasses='square', frame='#2a2320'), expr='neutral',
                 top=dict(kind='blazer', color='#5a4a3a', inner='#e8e2d2'), bottom=dict(kind='slacks', color='#3a3a42'),
                 shoes=dict(kind='dress', color='#2a2026'), shape=MAN),
    'fan6': dict(name='a fan', role='runner', body='kid', tall=1.04, skin='#e8b48f', brow='#2a1a10', mouth='#6a2a2a',
                 hair=dict(style='quiff', color='#5a3a20'), expr='neutral',
                 top=dict(kind='tee', color='#f1eee6', stripe='#c8a23a'), bottom=dict(kind='shorts', color='#2a3550'),
                 shoes=dict(kind='sneaker', color='#f2f0ea', accent='#c8a23a'), shape=dict(chest=(0.9, 0.92), pill=True)),
})
