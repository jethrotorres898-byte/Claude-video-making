# What four Claude video repos do, and what Jax takes from them

Studied 2026-11-03, read only (nothing from them was run or copied):

- [JohnHeibel/ClaudeAnimationBase](https://github.com/JohnHeibel/ClaudeAnimationBase): one character, Clawd, animated in p5.js with a long rule book (`ANIMATION_GUIDE.md`).
- [Vincentwei1021/mg-styles-15](https://github.com/Vincentwei1021/mg-styles-15): 15 ten-second motion-design films, each a web page that draws any time `t`, plus `audio.py` and a shared `cues.json`.
- [lemomo-ai/lemo-opuscar](https://github.com/lemomo-ai/lemo-opuscar): a 60-style film library with a directing method (`DIRECTOR.md`) and a build method (`TECHNIQUE.md`).
- [athemeroy/awesome-claude-5-5-videos](https://github.com/athemeroy/awesome-claude-5-5-videos): a catalogue and study of 424 Claude-made videos, with a production-brief template.

## What they all agree on

| Idea | Where it comes from | What it means for Jax |
|---|---|---|
| Every frame is a pure function of time | all three code repos | Already true in `animate.py`; kept. |
| One cue sheet drives picture and sound | mg-styles `cues.json`, lemo `timeline.js` | `cues.json` now feeds both `v2.py` (picture) and `sound.py` (audio), so every pop, take and scratch lands on its sound. |
| Faces act, they never snap | ClaudeAnimationBase `emotions()` | Each face change gets a squash-down anticipation, a two-frame stretch smear that hides the swap, then a bounce that settles. |
| Something always moves, but nothing jitters | ClaudeAnimationBase "alive", lemo "camera smooth every frame" | Slow camera drift and idle sway, no line boil (you asked for no shaking). |
| A transition at every seam | ClaudeAnimationBase rule 6, lemo §8 | Iris in on Jax, a whip punch-in into Day 1, a smash cut with a flash on the record scratch, iris out on his face. |
| Cause, then reaction, one read at a time | ClaudeAnimationBase rule 4 | The cash register rings before the money falls, and the scratch comes before the angry face. |
| Hold text long enough to read | lemo §7: hold (letters ÷ 15 + 1.5) s | Shots were lengthened; the Day 2 line now stays up about 4 s. |
| Variety-show captions | mg-styles "Hanazi" film | Three-layer lettering (fill, white stroke, ink outline, drop shadow), each word popping 0 → 115 % → 100 % in 8 frames, 2–3 frames apart, each with a pop sound. |
| Painted reaction marks | ClaudeAnimationBase emotes | A "?" over the hook, a sparkle on the smug grin, steam puffs rising on every huff. |
| Sound is half the film | lemo §6 | Three layers: street ambience, a sound for every action, and music. The music cuts to silence just before the turn, and the first sound after it is the record scratch. |
| −14 LUFS, true peak ≤ −1 dB | lemo and mg-styles | Two-pass loudness normalisation in ffmpeg. |
| Review with sheets and strips | all three | Contact sheet every 0.5 s, frame strips at every transition, loudness and black-frame checks. |
| Storyboard first, with "reads" | ClaudeAnimationBase workflow | `STORYBOARD.md`. |
| Credit the human inputs | awesome-claude-5-5-videos | Jax's design and every drawing of him are yours; the code moves them and draws the street. |

## What doesn't fit, and why

- **Line boil and "on twos"** (ClaudeAnimationBase, mg-styles cel film): left out, because you said you hate the shaking.
- **"No text"** (ClaudeAnimationBase): left out, because "What if…" captions are part of your format.
- **p5.brush, three.js, headless Chrome**: not needed; the Python pipeline here already renders frames deterministically.
- **TTS voice** (lemo uses Kokoro): this repo already has a Kokoro pipeline (`tools/voicekit.py`), but the voice model (about 300 MB) isn't on this PC. It's the next step if you want narration.
