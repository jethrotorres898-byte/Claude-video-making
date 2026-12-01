# "A Venus flytrap can count": plan

A vertical fun-fact short (1080×1920, 30 fps, about 35 s) in the painted cartoon style of `STYLE.md`. Jax shows off
his potted Venus flytrap in a warm greenhouse and learns, the hard way, that it counts. Facts and sources are in
`FACTS.md`.

## Style frame (approved step)

`style_frame.png` is the hero shot, painted by `hero.py`:
- Jax with the cap, green hoodie and canvas apron, laughing, fist on his hip.
- He holds a potted flytrap beside his head: three open traps facing the viewer and one shut trap. The pot has a
  moss top and a "DO NOT TOUCH!" sticker.
- The greenhouse: glass roof and frames in perspective, shelves of pots, hanging pothos, a potting bench and a
  watering can, terracotta floor tiles, a stack of pots, a soil sack with a trowel, and sun rays from the upper right.

`style_frame_vs_refs.jpg` puts it next to the creator's reference panels.

## Script (draft)

The RicksClips formula (a paradox first, escalation, "You see," then a twist), told with the creator's existing
flytrap fact:

1. **Hook:** "This plant can count."
2. "Inside every trap are tiny trigger hairs."
3. "Touch one... nothing happens. It could just be a raindrop."
4. "But touch a second one within twenty seconds..." **SNAP.** The trap shuts in a tenth of a second.
5. **Pivot:** "You see, it counts every touch. The more the bug struggles, the more digestive juice it makes."
6. "It counts so it never wastes energy on a false alarm."
7. **Twist:** Jax pokes a trap once. Nothing. He grins, pokes it again... **SNAP** on his finger. His face drops.
   Pause. "...It counted."

## Shots

| # | Time | Shot | Jax |
|---|---|---|---|
| 1 | 0–4 s | The style frame: Jax proudly holds the flytrap up | Laughing |
| 2 | 4–10 s | Push-in to one open trap: the trigger hairs glow one by one | Out of frame |
| 3 | 10–16 s | A raindrop hits one hair, counter "1", nothing. A fly lands, touches a second hair, counter "2", SNAP | – |
| 4 | 16–24 s | "You see,": the shut trap wiggles, counter climbs, juice drops along the seam | Glasses, pointing |
| 5 | 24–29 s | Energy battery stays full, "false alarm" check | Content |
| 6 | 29–35 s | Back to the hero framing. One poke, nothing; second poke, SNAP on his finger, shocked face, hold one second | Shocked |

## How it's built

- **Paintings**:
  - painted by code with `lib/handpaint.py`, using brush-like shapes, ink outlines, painted shade and light, and a
    texture and colour-grade finish matched to the reference statistics
  - plants and the flytrap come from `lib/plants.py`
  - each painting is split into layers (far, mid, near, foreground) so the camera can move with depth
- **Characters**: `lib/paintman.py`. The same stickman for everyone, with sleeves tucked behind the body. Clothes and
  hats change per character.
- **Motion**:
  - smooth at 30 fps with nothing shaking
  - acted face changes and eased camera moves
  - the trap SNAP is the one fast hit
- **Sound**: synthesised effects (pop, snap, buzz, drip, chime) and a light music bed, mixed to −14 LUFS.
- **Voice**: still open. It could be the creator's own ElevenLabs voice, as in the existing flytrap video, or a
  local text-to-speech voice.

## Order of work

1. Style frame. Done, waiting for the creator's verdict.
2. The trap close-up painting, then the other poses and faces as stills.
3. Animation, captions, sound, voice.
4. Review every shot with frame strips, then render.
