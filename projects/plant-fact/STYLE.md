# Style guide: painted cartoon stickmen

Built from the creator's reference pictures in `refs/`: `ref_panels.webp` (ten scenes), `ref_scoreboard.webp`, and two
more sheets shared in chat (a second ten-scene sheet and a plant-themed sheet: plant shop, greenhouse, garden, bonsai,
sunflowers). The first two were measured on their pixels; the chat-only sheets were studied by eye and agree with
every rule below. `style_board.jpg` shows the measurements next to the source crops.

All character sizes are relative to the head diameter **D**.

## 1. The character

One shared stickman; characters differ by hair, clothes and accessories.

**Hair** (`paintman.hair`, used with `hat="hair"`, or `"hair:<style>"` for another entry in `HAIRSTYLES`) is
natural, as in RicksClips. The creator rejected the spiky hair from the Jax sheet ("looks like a sea urchin"), so no
spikes and no locks sticking out. The `swept` style:
- one smooth shape, dark brown `#563620`, with an ink outline as heavy as the head's
- hugs the skull, with a little more volume at the front of the crown (about 0.25 R above the skull there)
- falls from a parting near the back of the crown
- the fringe sweeps across the forehead in one smooth S-curve toward the side he faces, ending in a soft point at
  the temple, well above the eyes
- covers the back of the head down to ear level
- inside it: brush strokes laid along the way the hair falls, a few thin strand lines (1.6% of D) and a broken
  highlight band of short, soft strokes on the side facing the light
- a soft lilac shadow on the forehead under the hairline, falling away from the light

Thin locks that poke out past the outline turn into black hooks under the 5.6% outline, so the outline stays smooth.

Hats (caps, beanies, bucket hats), headphones and glasses are accessories on top of that. With hair, the face sits
at the middle of the head, as in RicksClips.

### Head
- A circle, filled warm cream `#F3E2CF` (range `#EFDAC4`–`#F9EBDD`). Never pure white.
- Outline: **5.6% of D**, warm ink `#241A19` with soft anti-aliased edges. Never pure black. Measured on the bald
  library character, where the ring is clean.
- The head takes the scene's light: lilac in a purple room, golden at sunset, cool in rain. Mix about 10–15% of the
  key light colour into the cream.
- Shading: a soft crescent of darker cream on the side away from the light, about 12% of D wide. A hat or cap brim
  casts a soft lilac-grey band (about 6% of D) across the face just under the brim.

### Faces (simple, always drawn in ink)
Face strokes are much thinner than the head outline. Measured on seven reference heads:

- **Laughing (default)**:
  - Eyes are small closed upward arcs, 13.5% of D wide and 6.5% of D tall, with a stroke of only 3.3% of D (about 60%
    of the head outline) and round ends.
  - The mouth is a D-shape with the flat side up, 31% of D wide and 23% of D deep, outlined at 4.4% of D. It has a
    white upper-teeth band along the top, a dark red-brown inside `#5B2727` and a salmon tongue `#E07A6E` at the
    bottom.
- **Content**: closed arcs with a small upward smile curve.
- **Profile or looking away**: one small dark oval eye near the edge, with a tiny mouth line or none.
- **Face placement follows RicksClips** (the creator's correction: the face must not slide far to the side). Positions
  are in units of the head radius R from the head's centre, measured on four RicksClips heads:
  - The face stays near the middle of the head. When he turns, it slides only about 0.25 × turn toward that side,
    which is 0.14 R for the usual turn of 0.55.
  - The eyes are about 0.56 R apart, a little above the middle (y about −0.1 R). The far eye is about 90% as wide.
  - The mouth's top edge is at about +0.17 R, centred under the eyes.
- **Cap**:
  - The edge where the cap meets the face is a gentle curve that bulges upward. It runs from (−1.0, +0.02) at the back
    of the head to (+0.97, −0.5) over the brow, so the eyes sit well clear of it.
  - The crown is tall and puffy, rising to about −1.42 R, half a head above the skull.
  - The brim runs from the front of the edge out to about (+1.48, −0.74).
  - Outlines match the head (5.6% of D). A soft lilac-grey shadow sits just under the edge.

`face_overlay_check.png` shows the painted head beside two RicksClips heads at the same size, on the same grid.
- Glasses are thin round rims (3% of D) with a bridge and a short temple line to the head's edge.

### Body
- Standing height **3.5–4 D**. The head sits straight on the torso, with no visible neck.
- Torso about 1 D tall, usually covered by clothes. Legs about 1.6 D. Arms about 1.25 D.
- Arms and legs are plain stick lines, **6.5% of D thick**, with no sleeves (the creator's choice: keep it a stick
  man). They have round ends and bend at knees and elbows as gentle curves, never sharp angles.
- The arms are drawn **behind the body**, so they come out from under the sides of the top with no shoulder bulge.
- **Hands** are solid ink silhouettes: a small palm about 16% of D wide, with four fingers and a thumb as rounded
  strokes about 5% of D thick. A holding hand wraps its fingers over the object, as in the coffee cup and walking
  stick panels.
- **Feet** are a short L-shaped stroke at the end of the leg, or a small rounded dark shoe, about 18% of D long.

### Clothes
- Hoodies, jackets, aprons, raincoats and overalls. Each has a flat base colour, a darker shade on the side away from
  the light (about 25% darker and slightly cooler), and a light rim along the lit edge.
- Seams, folds, zips, drawstrings, pockets and buttons are drawn in thinner ink (about 50% of the outline weight).
- Clothes are outlined at **4% of D**, a bit lighter than the head. Plant and prop lines are thinner again.

## 2. The world

- **Outlines everywhere**. Background lines are about half the character line and tinted toward the object's colour
  (dark brown on wood, dark green on leaves). They get thinner and lighter with distance.
- **Painted colour, kept clean**: the creator rejected a blotchy, mottled texture. Each material gets:
  - a flat base colour with a soft gradient across the shape (lighter toward the light)
  - a soft-edged shade on the side away from the light
  - a soft rim of light on the edge facing it
- **Visible brush strokes are the signature** (the creator asked for them to make the style unique). Every painted
  surface carries real brush marks (`handpaint._brush_tone`):
  - Each mark is tapered and overlaps the others, slightly lighter or darker than the base.
  - Fine bristle streaks run along each mark.
  - The marks follow the surface: along boards, frame bars and tiles, along the way the hair falls (`brush_flow`),
    and in broad slanted strokes across the sky (`brush_over`).
  - Strength is set per layer: about 0.5 for the background and sky, 0.4 for clothes, 0.5 for hair.
  - Faces, mouths and ink shapes stay clean, with no strokes.
  - This is different from the blotchy noise texture that was rejected. Apart from the strokes, the paint is clean,
    with only a fine film grain.
- **Light**: one strong key light per scene (sun, window or lamp). It is warm and golden (`#FCA43A` to `#FCE48A`),
  with long soft cool shadows and a glow around light sources.
- **Depth**: far things are lighter, bluer, lower in contrast and less detailed. The background is softly out of
  focus behind the characters, as in RicksClips: the outside sky is the softest, then the far wall, then the shelves.
  The character and what they hold stay sharp.
- **Composition (vertical)**:
  - The character is large, about 40–55% of the frame height, with the head in the upper half.
  - Both sides of the frame are full of props (shelves, plants, lamps).
  - Foreground props sit along the bottom edge (pots, books, a bench edge) to give depth.
- **Saturation** is rich but not neon: mean saturation 70–150 out of 255, mean brightness 105–180 out of 255.

## 3. Plants (from the plant-themed sheet)

- **Terracotta pots**:
  - an orange-brown base, darker on the shaded side
  - a rim band with its own outline
  - a small light highlight on the lit side of the rim
- **Leaves** are pointed ovals or heart shapes:
  - a mid-green base, lighter yellow-green on the lit half and darker blue-green on the shaded half
  - a midrib line, with a few vein lines on big leaves
  - a dark green outline, thinner than the character's
- **Greenhouses and shops**: wooden shelves of pots, hanging baskets with trailing vines, warm window light in rays,
  terracotta floor tiles and hanging wooden signs.
