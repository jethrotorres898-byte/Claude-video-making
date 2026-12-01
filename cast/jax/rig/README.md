# Jax code rig

Jax drawn entirely from code: a skeleton you pose with numbers, drawn as vector shapes at any size. Nothing is
pasted as an image. The look comes from the creator's sheets (`../jax_sheet_*.jpg`): the head, hair, faces and open
hands are traced from them into vector outlines, and the torso, neck, arms, legs, feet and the other hands are drawn
to the same measurements and line weights.

| File | What it does |
|---|---|
| `trace.py` | Traces the neutral head, the open hands and feet into `parts.json` (fill, hair, dark strands, highlights, ink). |
| `trace_heads.py` | Traces all 28 expression heads from the sheets, scaled to the neutral head and pivoting at the chin. |
| `rig.py` | The skeleton and drawing: hips, bean torso, neck, head, two-bone arms and legs with IK, hands, feet. |
| `poses.py` | Key poses (idle, shrug, wave, point, hands up, hands on hips, fists, slump, jump, laugh, dizzy) and `blend()`. |
| `motion_test.py` | A 7.4 s test: breathe, blink, crouch, jump, land, wave, smug, stomp, shrug. |
| `compare.py`, `sheet.py` | The neutral pose over the original drawing, and model sheets of faces and poses. |

## Posing

```python
import rig, poses
cv = rig.Canvas(1080, 1920, 2.2, origin)            # pixels per sheet unit, world point at the top-left
rig.draw(cv, {"wrist_r": poses.rel((352, 268)), "grip_r": "flat", "lean": 4}, "head_excited")
image = cv.result()                                  # BGRA
```

Pose fields (all optional; see `rig.NEUTRAL`):

- Body: `root` (hip centre), `lean` (degrees), `squash` (torso stretch/squash, volume kept)
- Head: `head_tilt`, `head_shift`, `head_scale`, `head_squash`, `hair_swing` (tips lag a turn), `blink` (0–1)
- Arms: `wrist_l`/`wrist_r` (targets), `elbow_l`/`elbow_r` (`"out"`, `"in"` or ±1), `arm_l`/`arm_r` (lengths),
  `grip_l`/`grip_r` (`open`, `relaxed`, `flat`, `fist`, `point`, `thumb`), `hand_l`/`hand_r` (extra rotation)
- Legs: `ankle_l`/`ankle_r` (targets), `knee_l`/`knee_r`, `foot_l`/`foot_r` (rotation)

Heads: `head_neutral` plus `head_<name>` for smug, smirking, joy_tears, furious, overwhelmed, smirk_wink, in_love,
sleepy, skeptical, excited, confused, angry, sad, shocked, disgusted, determined, exhausted, dizzy, panicked, nervous,
grinning, sick, crying, shout, depressed, shocked_tears, suspicious (and enraged, which still needs its crop fixed).

## Rebuild

```sh
python trace.py .. parts.json
python trace_heads.py .. parts.json
python motion_test.py ../../../projects/jax-sample/rig_motion_test.mp4
```

Needs numpy and opencv-python-headless.
