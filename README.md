# Claude video making

Videos rendered from code: HTML/SVG animations stepped frame by frame in headless
Chromium, soundtracks synthesized in numpy, voiceovers from Kokoro text-to-speech,
all muxed with ffmpeg.

## Projects

- `projects/tjr-story/`: "The Student & The Teacher", 40s vertical stickman story told with
  captions (script in `SCRIPT.md`). Output: `output/tjr-story.mp4`.
- `projects/millionaire-story/`: "How I Got This Car", 70s vertical stickman story with a
  first-person voiceover, lip sync and word-by-word captions (script in `SCRIPT.md`).
  Output: `output/millionaire-story.mp4`.
- `projects/class-story/`: "They Laughed In Class", 48s energetic story in my own "Inkman"
  style (front-facing rubber-hose stickmen, bright comic worlds, beat-synced cuts), with five
  voices and a synthesized class laugh (script in `SCRIPT.md`). Output: `output/class-story.mp4`.
- `projects/side-hustle/`: "The Side Hustle", 52s dramatic neon-noir trailer (rim-lit silhouettes,
  letterbox, film grain, holographic UI, trailer score) with a deep narrator (script in `SCRIPT.md`).
  Output: `output/side-hustle.mp4`.
- `projects/dog-story/`: "Rags to Riches: Dog Edition", 56s comedy with painted, shaded dogs; the
  story is told through synthesized barks whose tone fits each moment, with "dog translation"
  subtitles (script in `SCRIPT.md`). Output: `output/dog-story.mp4`.
- `projects/dog-story-2/`: "Rags to Riches 2: The Glow Up", 62s sequel: cheated on, taught by a
  painted TJR, the ex comes back and gets rejected, gown reveal and a delivery-dog punchline
  (script in `SCRIPT.md`). Output: `output/dog-story-2.mp4`.
- `projects/dog-story-3/`: "Rags to Riches 3: Brodie", 70s: a beagle fired in the rain meets TJR at a
  bus stop, two years of lessons, then he buys the store that fired him. TJR speaks in a synthetic voice
  with lip sync (script in `SCRIPT.md`). Output: `output/dog-story-3.mp4`.

- `projects/toon-test/`: 8s motion test of the new toon style (Brodie walks in, turns, waves and
  barks; TJR answers with lip sync). Output: `output/toon-test.mp4`.
- `projects/flytrap-live/`: "A Venus flytrap can count", 54s vertical frame-by-frame version made from
  the creator's 15 pictures (`shots/`), with their ElevenLabs narration plus a recorded call to action,
  word-by-word captions, sound effects and music; every cut and beat is tied to a word of the voice.
  Output: `output/flytrap-live.mp4`.
- `projects/livingroom-live/`: 9s vertical flipbook made from the creator's own living-room frame
  (`source.jpg`): every one of the 270 frames is the original picture with small changes made from its
  own pixels (his glance, head tilt and happy blink; the cat's blink, slow blink and tail sway; both
  breathing; the curtain; a slow camera push). Output: `output/livingroom-live.mp4`.
- `projects/rickclips-study/`: style study of five RicksClips3000 shorts: script formula, lighting,
  contrast, camera, editing, effects and caption specs (`STUDY.md`) plus the five transcripts.
- `projects/flytrap-fact/`: "A Venus flytrap can count", 45s 16:9 plant fact in the creator's
  watercolor paper-cut style, narrated with their own ElevenLabs voice; every beat is cued to a word
  of the narration (script and shot list in `SCRIPT.md`). Output: `output/flytrap-fact.mp4`.
- `projects/all-nighter/`: "Studying can make you dumber", 42s vertical school-science short in the
  painted-stickman style (`projects/plant-fact/STYLE.md`). Jax pulls an all-nighter while his friend never
  studies. The fact is a real Harvard sleep study: memory was 19% worse after a night without sleep. It is told
  with painted sets, chalk charts, brain scans and a sleepy laptop, and ends on the call to action "tag your
  friend who doesn't study but always passes". It is narrated in the creator's ElevenLabs "Goat Stoner" voice
  with real recorded effects and music from Mixkit (`SOUNDS.md`). Script, sources and shot list are in
  `SCRIPT.md`. Output: `output/all-nighter.mp4`.
- `projects/eiffel-con/`: "The man who sold the Eiffel Tower", a 69s vertical true-story short for the history
  channel, in the painted-stickman style with a warm old-film finish. In 1925 the con man Victor Lustig faked
  government letters, "sold" the tower for scrap to André Poisson, took a bribe on top, and fled; his second try
  ended with the police, and his death certificate listed him as an "apprentice salesman". Painted 1925 Paris,
  a hotel salon, a night train, a prison cell and the sea off New York, with fedoras, bowlers and a kepi on the
  cast. Narrated in the creator's ElevenLabs "Goat Stoner" voice with Mixkit recordings (`SOUNDS.md`). Script,
  sources and shot list are in `SCRIPT.md`. Output: `output/eiffel-con.mp4`. (Zaxfacts channel.)
- `projects/late-genius/`: "Late to class, he solved the unsolvable", a 58s school story for Zaxschool (then called Jaxvu). In 1939 George
  Dantzig arrived late to class at Berkeley, took two famous unsolved statistics problems on the board for homework,
  solved them, and his professor later accepted them as his PhD thesis. A lightly film-toned 1939 flashback (the
  lecture room, his room with the Campanile in the window, a towering pile of papers, an 8 a.m. knock at the door),
  closed by Jax in today's classroom. Goat Stoner narration, Mixkit sounds (`SOUNDS.md`), sources in `SCRIPT.md`.
  Output: `output/late-genius.mp4`.
- `projects/emu-war/`: "Australia went to war with emus... and lost", a 59s Zaxfacts true story. In 1932 Western
  Australia's farmers, many of them veterans, asked for machine guns against about 20,000 emus; Major Meredith's
  small force saw the flock split up, a gun jam at the dam ambush and a truck fail to catch them, gave up within a
  week, came back and was recalled again. Painted wheat paddock, outback dam and dirt track, painted emus
  (`lib/emu.py`) and a slouch-hatted cast, with the old-film finish. Goat Stoner narration, Mixkit sounds
  (`SOUNDS.md`), sources in `SCRIPT.md`. Output: `output/emu-war.mp4`.
- `projects/love-focus/`: "Being in love can wreck your focus", a 49s Zaxschool science short. Leiden University
  tested 43 students who had just started dating: the more in love they were, the worse they were at ignoring
  distractions (van Steenbergen et al., 2014). Jax, with heart eyes, and the girl at the next desk (a new bob-with-bangs
  hairstyle in `lib/paintman.py`), the study on the chalkboard, a Stroop test on the laptop, a falling chalk chart and
  a brain-energy bar; ends with a share call to action instead of "tag". Goat Stoner narration, Mixkit and Pixabay
  sounds (`SOUNDS.md`), sources in `SCRIPT.md`. Output: `output/love-focus.mp4`.
- `projects/mincemeat/`: "A dead man fooled Hitler", a 68s Zaxfacts true story. In 1943 British intelligence
  dressed the body of a homeless man, Glyndwr Michael, as the fictitious Major William Martin, chained a briefcase of
  fake letters (naming Greece, not Sicily) to him and let him wash up in Spain; the letters reached Hitler, who moved
  a tank division to Greece, and Sicily fell in 38 days instead of the expected 90. A 1943 London office, a map room,
  the night sea, the coast and the cemetery at Huelva, a Mediterranean map drawn from real coordinates, and a
  caricatured Hitler with no Nazi insignia; the old-film finish. Goat Stoner narration, Mixkit sounds
  (`SOUNDS.md`), sources in `SCRIPT.md`. Output: `output/mincemeat.mp4`.
- `projects/extra-kid/`: "The extra kid in every class photo", a 56s Zaxschool scary story (made up, and labelled
  so). Jax's class has 24 kids but this year's photo has 25: a pale kid in an old-fashioned sweater vest, right behind
  Jax, who is also in every old class photo in the hallway, never older and a little closer to the front each time;
  then he is gone from the photo, and someone taps Jax on the shoulder. Six painted class photos (`photos.py`, 24 kids
  each, aged to their year), Jax's classroom, a hallway under a stuttering tube, and a cold, dim grade. Goat Stoner
  narration, Mixkit sounds and the creator's Pixabay heartbeat (`SOUNDS.md`). Output: `output/extra-kid.mp4`.
- `projects/cottingley/`: "Two girls fooled Sherlock Holmes's creator with paper fairies", a 65s Zaxfacts true story.
  In 1917 two cousins in Cottingley photographed "fairies"; in 1920 Arthur Conan Doyle published the photos in The
  Strand Magazine as evidence that fairies are real; in 1983 the cousins confessed the fairies were drawings copied
  from a children's book, cut out and held up with hatpins, though Frances always said the fifth photo was real.
  Cottingley Beck, a 1917 parlour, a red-lit darkroom, Doyle's study, our own paintings of the first and fifth
  photographs, paper fairies, and new 1910s dresses and a walrus mustache in `lib/paintman.py`; the old-film finish.
  Goat Stoner narration, Mixkit sounds (`SOUNDS.md`), sources in `SCRIPT.md`. Output: `output/cottingley.mp4`.
- `projects/teen-tv/`: "A 14-year-old invented electronic TV while plowing a field", a 60s Zaxschool true story. In
  1921 Philo Farnsworth, plowing row by row, thought a picture could be sent line by line with electricity; he drew it
  on the blackboard for his chemistry teacher, built it in 1927 (a straight line, then a dollar sign for his
  investors), turned down RCA's $100,000, and won the court case, helped by his teacher's sketch from 1922. A field
  with a horse and plough, the field from above, a blueprint of the idea, his lab, RCA's city and a courtroom, a
  1920s receiver, camera and sketch; the film-toned flashback ends in Jax's classroom in full colour. Goat Stoner
  narration, Mixkit sounds (`SOUNDS.md`), sources in `SCRIPT.md`. Output: `output/teen-tv.mp4`.
- `projects/ghost-army/`: "America fooled the Germans with tanks full of air", a 74s Zaxfacts true story. The Ghost
  Army (the US Army's 23rd Headquarters Special Troops, about 1,100 men, many of them artists) fooled the Germans in
  1944-45 with inflatable tanks, recorded sounds played through giant speakers and fake radio messages; two Frenchmen
  on bikes saw four GIs lift a tank ("The Americans are very strong"); the story stayed secret until 1996, and the unit
  was awarded the Congressional Gold Medal in 2022. Normandy fields by day and night, the camp, a war-room map, the
  view from a spotter plane, a radio tent above a German bunker, a veteran's living room and the Capitol; a Sherman-style
  tank that sags and inflates, a truck, a plane, a loudspeaker half-track and more; new M1 and plain German helmets, a
  beret, a flat cap and a WWII field jacket in `lib/paintman.py`. Goat Stoner narration, Mixkit sounds (`SOUNDS.md`),
  sources in `SCRIPT.md`. Output: `output/ghost-army.mp4`.
- `projects/style3d/`: a style test after Ricks Clips' method, with flat characters in a real 3D world and a camera
  that changes angle and glides. It recreates the Ghost Army opening in Blender 5.2 (EEVEE, on the GPU): a Normandy
  field with 3D grass tufts, hedgerows, trees, a farmhouse, hills and a full-size Sherman-style tank. Our painted cast
  stands in it as flat cards that take the light and cast shadows. `cards.py` poses the cast into transparent cards;
  `scene.py` builds the world and renders each view (the lit picture plus depth, normal and ink-weight passes) from
  three angles, or a camera glide with `clip`; `post.py` adds ink lines on the 3D edges, haze, depth of field, the
  grade, Zaxfacts' film tone and a caption.

  ```sh
  python projects/style3d/cards.py /tmp/s3d/cards
  blender --background --python projects/style3d/scene.py -- /tmp/s3d/cards /tmp/s3d/r        # or add: clip 90
  python projects/style3d/post.py /tmp/s3d/r/wide /tmp/s3d/wide.png "America"
  ```
- `projects/teen-proof/`: "Two high school girls proved the impossible, for a $500 prize", a 65s Zaxschool true
  story and the first video in the 3D look. In 2022 Calcea Johnson and Ne'Kiya Jackson took on their New Orleans
  school's bonus question (a new proof of the Pythagorean theorem), did it with trigonometry, long thought impossible,
  presented it in Atlanta ("Are you joking?"), got the keys to the city and published ten proofs; neither is going
  into math. Five real 3D sets in one Blender scene (`world.py`, textures from `paint.py`): the classroom, a bedroom
  at night whose bin fills with crumpled paper, the conference hall, a giant Pythagoras diagram and city hall. The
  camera keys in `shots.py` give every shot its angle and glide; `edit.py` inks and grades each render and stands the
  painted cast in it through the same camera (scaled by distance, hidden behind nearer furniture, with contact
  shadows and depth of field), then adds the labels, bubbles and captions. A new round-bun hairstyle (`hair:puff`)
  in `lib/paintman.py`. Goat Stoner narration, Mixkit sounds (`SOUNDS.md`), sources in `SCRIPT.md`. Output:
  `output/teen-proof.mp4`.
- `projects/redesign/`: five new looks for Jax, made on 2026-11-26 when the painted cast started to feel stale.
  `lib/jax3d.py` builds him in 3D from smooth shapes: side-swept hair whose front edge is the fringe, a hoodie with
  hood, drawstrings and pocket, a backpack whose strap one hand grips, jeans and sneakers. Each look has its own
  proportions, face and materials:
  - `toon`: a 3D cartoon with cel shading from a fixed key light and an ink outline (an inverted hull).
  - `clay`: a stop-motion puppet with lumpy, thumb-marked clay and bead eyes, lit by the room.
  - `faceless`: a true-crime reconstruction figure with real proportions and a mannequin head.
  - `noir`: a 2D comic noir. Hard black-and-white shading, and only the hoodie stays green.
  - `flat`: a 2D cartoon with flat colours, a thick outline and bean eyes.
  - `fit`: the one the user asked for next. He is drawn flat (even colour, bold outline, bean eyes) but lit by
    the scene, the way RicksClips' flat cast sits in its 3D world. The material gathers the room's light with a
    normal turned mostly towards the camera, so the light lands evenly, like on a drawing, in the lamp's colour
    and with real cast shadows. It adds a small cel shadow on the side away from the light and a rim where a light
    behind him catches his edge. He renders in the scene's own pass and colour grade, with a soft contact shadow
    under his feet. `jax3d.FIT` sets how strongly each shot's light lands on him.

  The scripts:
  - `lineup.py` lines them up on a plain floor.
  - `options.py` stands each one in the school's ground-floor hallway at night and renders a wide shot and a
    close-up. The glowing looks get the two passes of the 2D cast (flat and bright, with real shadows).
  - `post.py` gives the noir its ink and halftone grade and lays out the comparison sheet.
  - `fit.py` shows the `fit` look in three lights: the hallway after hours with one warm lamp, classroom 104 in the
    morning sun, and the front path at sunset, plus a close-up. `post.py fit` lays them out against the flat look.
  - Ten designs for Jax that look 2D and fit the world, from the user's next ask ("i mean design not characters").
    They are listed in `jax3d.DESIGNS`: `round` (a big round head, a bean body, stick limbs, ball hands), `fit`,
    `chibi`, `lanky`, `anime` (big eyes), `blocky` (a rounded-square head, a boxy body), `paper` (a white sticker
    border inside the outline), `ink` (a brushy outline and hatching in the shadows), `soft` (no outline, pastel) and
    `minimal` (dot eyes). `designs10.py` renders each one full length and close up on the front path at sunset, and
    `post.py designs` lays out the sheet.
  - Ten more in other art styles ("make 10 more and do different style"), listed in `jax3d.DESIGNS2`:
    - `hose`: a 1930s rubber-hose look, with pie-cut eyes, white gloves and noodle limbs.
    - `noir2`: lit by the scene, then inked to black and white. Only the hoodie stays green.
    - `neon`: a dark body with a glowing outline and eyes.
    - `story`: watercolour-like fills and a brown, brushy line.
    - `retro`: 1950s flat graphic shapes.
    - `vinyl`: glossy, like a collectible toy.
    - `crayon`: streaks of paper show through the colour.
    - `shadow`: a silhouette with glowing eyes and a rim of light.
    - `pop`: halftone dots in the shadows.
    - `pencil`: a notebook doodle with hatching.

    They are all options of `mat_fit` and of the figure, and all lit by the scene.
    `post.py designs <dir> <sheet> 2` lays them out.
  - Ten flat 2D designs, from the user's "just 2d not 3d" and "2d characters like flat not 3d". They live in
    `lib/flat2d.py`, which draws Jax as a flat picture with toon2d's supersampled canvas. The styles are clean
    cartoon, round stick, chibi, anime, rubber hose, comic ink, paper cutout, marker doodle, geometric flat and
    watercolour. `flat2d.place()` stands the picture in a rendered shot: scaled to its height at the spot, tinted by
    the light, with a rim on the lit side, a cast shadow along the ground and a contact shadow.
    - `bg2d.py` renders the empty sunset shots and saves where the spot lands, the metre's size in pixels and the
      shadow direction.
    - `flat_world.py` places all ten and lays out the sheet, `designs_21-30_flat2d.jpg`.

    ```
    blender --background projects/school3d/school.blend --python projects/redesign/bg2d.py -- /tmp/bg2d 0.6 24
    python projects/redesign/flat_world.py /tmp/bg2d /tmp/flatworld projects/redesign/designs_21-30_flat2d.jpg
    ```
- `lib/cast3d.py`: ten original characters in the `fit` look, each built from a short recipe: Maya, Leo, Priya,
  Kenji, Mr. Hale, Coach Rita, Principal Moore, Earl the janitor, Officer Banks and Detective Vance. They have
  hair styles, hats, outfits, glasses, mustaches, stubble and props. I made them when I first read "make 10 new
  character" as ten new characters, and kept them for stories that need a cast. `projects/redesign/cast_lineup.py`
  lines them up, and `cast_school.py` shows them in the school.
  - The user picked design 15, `retro` (flat colour, no outline, dot eyes, stick limbs, ball hands), for the cast,
    with a body shape for each person. `cast3d.build(key, ..., style='retro')` builds a character in it, and each
    recipe's `shape` sets the body:
    - `pill`: a normal person, round-ended with straight sides (Jax, and thinner pills for Kenji and Mr. Hale).
    - `waist`: a womanly shape, with a narrow waist and wider hips (Maya, Priya, Principal Moore).
    - wide (Brock the bully), round (Benny), broad (Officer Banks) and chunky (Earl the janitor).

    `cast3d.RETRO` lists the ten. `projects/redesign/retro_cast.py` renders a group shot and each one full length on
    the front path at sunset. `post.py retro` lays them out as `retro_cast_sheet.jpg`.

  ```
  blender --background --factory-startup --python projects/redesign/lineup.py -- /tmp/lineup.png 0.6
  blender --background projects/school3d/school.blend --python projects/redesign/options.py -- /tmp/jax 0.6 all wide,close 24
  python projects/redesign/post.py /tmp/jax projects/redesign/options_sheet.jpg
  ```
- `projects/braille-15/`: "At 15, a blind kid invented a way to read with your fingers", a 72s Zaxschool true story
  (Louis Braille, 1812-1854), the first video in the reusable 3D school. It opens close on a fingertip reading the
  braille on room 104's sign (the school now has an accessible sign with real braille beside every classroom door),
  then Jax turns around and tells the story in two period sets built for it (`sets.py` -> `sets.blend`): his
  father's leather workshop in Coupvray and a classroom at the Royal Institute for Blind Youth in Paris, by day,
  at sunset and by candlelight. Each shot's background is rendered once (`bg.py`: ink lines, a little larger than
  the frame, plus a depth picture), and `edit.py` stands the painted cast in it frame by frame through the same
  camera, flat and bright as painted, facing what they look at (backs and all). `check_spots.py` proves nobody
  stands or sits inside furniture. Goat Stoner narration, Mixkit sounds (`SOUNDS.md`), sources in `SCRIPT.md`,
  upload text in `YOUTUBE.md`. Output: `output/braille-15.mp4`.

- `projects/new-kid/`: "The new kid was 25", a 65s Zaxschool true-crime story (James Hogue, 1985-1993), the first in
  the serious tone, with no share outro. The cast is the retro look (`cast3d` `style='retro'`), rigged and animated by
  `lib/rig3d.py` (walks, runs, idles, head turns, hands up, talking, blinks; `cast_new.py` adds this video's people:
  Hogue in five outfits, a reporter, police, runners and the race crowd). It plays in the school, Zaxford University
  standing in for Princeton (its "Zaxford" banners hidden), and this video's own sets (`sets.py` -> `sets.blend`): a
  Utah cell, the Harvard Mineralogical Museum, his room, and a field with a 400 m running track and a cross-country
  course with a FINISH banner. Each shot (`shots.py` -> `shots.json`) is a still background with ink lines (`bg.py`,
  which also draws still bystanders) and an animated actor pass on a transparent film through the same camera
  (`actors.py`: only the actors and lights render; `occluders` set pieces hide them where they stand behind
  furniture). `stage.py` sets both up the same way and takes the laptops out of the 1980s rooms. `edit.py` lays the
  actors over the backgrounds with soft contact shadows, slow push-ins, typed place-and-date labels, cards
  (`art.py`), word captions and a serious grade. `check_spots.py` proves nobody stands in furniture. Goat Stoner
  narration (serious read), Mixkit "Vertigo" and real effects (`SOUNDS.md`, `fetch_sounds.py`), sources in
  `SCRIPT.md`, upload text in `YOUTUBE.md`. Output: `output/new-kid.mp4`.

- `projects/school3d/`: Zaxschool's whole school in 3D, built once for every video (Blender 5.2, EEVEE). A
  three-storey brick school on a street with the front lawn, flagpole, school sign, a school bus, a parking lot, a
  basketball court and a sports field with a running track. On the ground floor: the lobby with the trophy case, the
  main office, five classrooms, the locker hallway, the cafeteria, the library, the science lab, the restrooms and the
  gym (two storeys tall). Upstairs, two more floors of classrooms (201-211 and 301-313) along their own locker
  hallways, with restrooms on every floor. The second-floor hallway looks down into the gym through windows. A
  U-shaped stairwell behind the restrooms connects all three floors, reached by a short corridor from each hallway.
  It has handrails, a tall window at every landing and the floor number on the wall. Each storey's inside is its own
  collection (`Floor1`-`Floor3`), so a shot on one floor doesn't trace the others. Upstairs spots and cameras in
  `school_marks.json` carry their height, and `sample2d.py` stands a card at any height, on a stair step for
  instance. Real scale, photo-scanned CC0 textures from Poly Haven (`fetch_assets.py`, into `tex/`), our own signs,
  posters and
  boards (`paint_school.py`, into `art/`), and ink outlines after Ricks Clips: every bevelled edge is a thin dark band
  of geometry, plus Blender's Freestyle silhouettes at a fixed pixel width that fade with distance (traced from the
  geometry, so they don't flicker). `build_school.py` saves `school.blend` and `school_marks.json` (each area's spots
  for characters and suggested cameras). The cast stays 2D: `lib/toon2d.py` draws the new-look characters (shaded
  bean bodies with clothing details, stick limbs, hands, sneakers, expressive brows), `cards2d.py` paints them for a
  shot and `sample2d.py` stands them in the school as cards that face the camera and cast shadows. The characters stay
  bright and flat, exactly as painted. Each shot renders twice: once for the school, with the characters invisible
  but still casting their shadows, and once for the characters alone in plain colour, with everything else cut out so
  nearer furniture still hides them. The second pass goes over the first. `CAST=lit` lights the cards by the room
  instead. `cards_old.py` paints the same shots with the earlier painted stickman cast (`lib/cast.py`). Each character
  faces what it looks at (a point, or the camera), not always the lens. From the shot's camera that picks the
  drawing: the face, turned toward the side it looks, or its back. A class seen from the back shows the backs of the
  students' heads (`Character(view='back')`: the back of the hair, the hoodie's hood, the dress's back collar).

  A town surrounds the school and shows through every window: streets with sidewalks and street lamps, rows of houses
  with porches, driveways and parked cars, corner shops, brick apartment blocks, a downtown skyline and hills on the
  horizon. The houses' windows are painted (`art/facade_*.png`) and light up at night. Each room only loads the part of
  town its windows face (`kit3d.TOWN_SEEN`), which keeps the Freestyle lines from tracing houses hidden behind walls.

  Lighting has four times of day, set by `kit3d.time_of_day()`: `morning` (the default: a low warm sun through the
  front windows), `noon`, `sunset` (a low orange sun from the south-west, a pink sky) and `night` (moonlight, lit
  windows, street lamps on, the school's lights brighter). There is one sun lamp; the sky photo's own sun is clipped
  off, so every shadow falls one way. Shots inside get a slightly brighter exposure.

  ```sh
  python projects/school3d/fetch_assets.py                 # textures and the sky (about 35 MB)
  python projects/school3d/paint_school.py
  cd projects/school3d
  blender --background --python build_school.py -- school.blend
  blender --background school.blend --python render_views.py -- /tmp/views hallway/long_west,class101/windows@night
  python cards2d.py /tmp/cards
  TIME=morning,sunset blender --background school.blend --python sample2d.py -- /tmp/cards /tmp/samples
  ```

  Freestyle is most of the render time: Blender traces the ink lines of every object that's switched on, whatever
  the resolution, while the same shot without lines renders in seconds.

  The brick shell (the outer walls with their windows and doors) is built in pieces, one per area: the collections
  `Shell_<area>`.
  - **How it's split:** `Split` in build_school.py routes each part to the areas it touches. A part shared by two
    rooms is one object linked into both collections. The parts are the same boxes as before, so there are no new
    joints.
  - **What an area loads:** the pieces around itself, around the areas in its near list, and around everything its
    storey's hallway can see (down a hallway you see the lobby, the stairs, the gym).
  - **The rest:** the `Building` collection keeps only what shows from outside (the slabs, roof, parapet, bands and
    base course). The `exterior` area loads everything. An area missing from the map gets every piece.
  - **Speed:** no measurable change. In a back-to-back test of the old and new school (four shots, twice each),
    some shots got a little faster and some a little slower, within run-to-run noise. The shell is not where
    Freestyle spends its time: indoors, a storey's whole inside (Floor1-3) is still one object, and shots out of
    windows spend most of their time on the town. Time renders back to back, on an otherwise idle machine.
  - **Trade-off:** indoors, the rest of the building is gone, so it no longer shades the ground seen out of a
    window. Looking out the back windows in the morning, the grass is sunlit rather than in the school's shadow.

  Freestyle also draws stray ink on walls in two cases, so the build avoids both:
  - Objects buried inside a wall show their ink through it. Anything fixed to a room's side wall is placed with
    `side_lines()`, which knows the end walls are thicker.
  - Very long edges passing behind an indoor camera get projected wrongly. Indoor shots don't ink the grounds and
    streets (`kit3d.show_areas`); seen through a window, they don't need it. The split shell keeps the building's own
    long walls out of indoor shots for the same reason (that was the faint line on the cafeteria ceiling).

- `projects/university3d/`: Zaxford University, a reusable 3D campus for any Zaxschool story set at a university,
  built with the school's tools and conventions (`kit3d`, the same bright flat cast, ink lines and times of day).
  - **The quad:** a fountain, benches, lamp posts with Zaxford banners, and trees.
  - **The Main Hall** (north): sandstone, with a columned portico and a clock tower with a belfry and a copper spire.
  - **The library** (west): its double-height reading room has a six-metre wall of books with a ladder, stacks,
    reading tables with green banker's lamps, and tall windows.
  - **The lecture building** (east): a tiered lecture hall with 192 seats, a stage, a projection screen with a slide,
    a chalkboard and a whiteboard.
  - **The dorm** (south-west): a two-person room on the third floor looking out over the quad, with beds, desks,
    posters, a pennant and fairy lights.
  - **The entrance:** a gate with the ZAXFORD UNIVERSITY sign, and a street beyond it.

  Cameras and marks (seats, chairs, beds, benches) are in `university_marks.json`, under the areas `exterior`,
  `lecture`, `library` and `dorm`. The .blend carries its visibility map, so `kit3d.show_areas`,
  `render_views.py` and the video pipeline's `bg.py` (projects/braille-15) work on it unchanged.

  Each building is four collections:
  - its walls;
  - its windows and doors (seen from both sides);
  - lit or dark room cards behind every window, which are shown from outside instead of the real rooms;
  - its trim and roof.

  A room's own shots leave out its building's cards and roof. Keep cameras about half a metre away from any geometry:
  edges passing right beside or behind the lens are what Freestyle draws as stray lines.

  The art (slide, chalkboard, crest, banners, sign, notice board, posters, pennant, book spines) comes from
  `paint_university.py`. Five extra Poly Haven textures (sandstone, red brick, herringbone parquet, carpet,
  herringbone paving) come from `fetch_assets.py`, into the shared `projects/school3d/tex`.

  ```sh
  cd projects/university3d
  python fetch_assets.py                      # after projects/school3d/fetch_assets.py (the shared textures, the sky)
  python paint_university.py
  blender --background --python build_university.py -- university.blend      # about 15 s
  blender --background university.blend --python render_views.py -- /tmp/uni exterior/path,lecture/stage@night,dorm/window
  ```

- `projects/zaxfacts3d/`: Zaxfacts' back lot, its own 3D world in its own file (`zaxfacts.blend`), kept apart from
  Zaxschool's school and university. It is built with the set kit `lib/setkit.py`, which makes history places in any
  era from a short recipe, so a new story doesn't need a new world built from scratch.
  - **Eras:** 1800s, 1920s, 1940s, 1960s and modern; 1900s, 1930s, 1950s and so on map onto the nearest one. Each
    era sets:
    - walls and wallpapers, floors, windows, doors and curtains;
    - lights: candles, globe bulbs, cone shades, dome lamps or LED panels;
    - desks, chairs, sofas, beds, stoves and fridges;
    - phones and typewriters, radios and TVs;
    - cars: carts, 1920s and 1940s cars, an army truck, 1960s and modern cars;
    - street lamps.
  - **Rooms** (`kit.room`): any size, windows on any walls, a door. They are dressed as an office, living room,
    bedroom, kitchen or classroom. Pieces only go where they fit around the windows and doors, and the windows look
    out on a street of the same era.
  - **Streets** (`kit.street`): Paris (stone fronts, mansards, cafés, an advertising column), London (brick
    terraces, a red phone booth, a postbox), an American main street (shops, awnings, signs) or modern. Each has
    parked cars of its era, street lamps that light up at night, and the street's end closed off.
  - **Countryside** (`kit.country`): a dirt road, a wheat field (see-through painted stalks), poplars and hills. It
    can have a farm (farmhouse, barn, haystacks), an army camp (tents, sandbags, crates, a flagpole, trucks, a map
    table), or both.

  Every place comes with marks (`zaxfacts_marks.json`) and cameras; a room's cameras are checked to stand inside it.
  Places sit 2 km apart. A video renders a place's background with `projects/braille-15/bg.py` (area = the place's
  name; the period-sets mode shows just that place), or builds its own sets file from a recipe. Pieces a new story
  needs go into the kit, so the next story has them.

  The art (wallpapers, shop signs per city, era posters, street names, book spines, a wall map, a chalkboard, a
  newspaper, wheat) comes from `paint_art.py`. Five extra Poly Haven textures (cobblestones, dirt, clay roof tiles,
  old floorboards, barn planks) come from `fetch_assets.py`.

  ```sh
  cd projects/zaxfacts3d
  python fetch_assets.py                     # after the school's and the university's (shared textures)
  python paint_art.py
  blender --background --python build_backlot.py -- zaxfacts.blend          # about 70 s
  blender --background zaxfacts.blend --python render_views.py -- /tmp/zf office_1920s/wide,paris_1920s/road@night
  ```

  A video's own sets, in a few lines:

  ```python
  import setkit as S
  kit = S.Kit()
  kit.room('lustig_hotel', era='1920s', size=(6, 5, 3.4), windows={'E': 2}, door=('W', 0), dress='living')
  kit.street('paris', era='1920s', style='paris')
  kit.save('sets.blend')
  ```

## Cast (toon style)

`cast/sheets/` holds front / side / back model sheets for every character in the toon style (bold
ink outlines, flat colours, tufted fur, characters standing upright) plus a cast lineup: Brodie,
the Boss, the Stray, Bella, Coco, the Bulldog and TJR (`golden.png` is the style reference match).
Rebuild with `SCALE=1.5 node tools/sheets.js cast/sheets lineup brodie boss stray bella coco bulldog tjr golden`.

## Clyde ("What If" channel)

`cast/clyde/` holds the reference sheets for Clyde, the "What If" channel's character: a stickman
with a round white head, messy spiky brown hair, a white body and stick limbs, drawn in a loose ink
style on cream paper. The sheets cover his expressions (excited, curious, confused, angry, sad,
shocked, disgusted, determined, silly, scared, exhausted, dizzy, mind-blown, panicked, smug, in love,
enraged, crying, scheming...), body poses, and "Mogger", his chiselled glow-up face for punchlines.

## Layout

- `lib/stickkit.js`: shared animation toolkit (stickman rig, faces, hair/beard/shades,
  props, charts, voice-synced captions).
- `lib/inkman.js`: the Inkman style (front-facing rig, accessories, sunbursts, slam text,
  punchy captions); builds on stickkit's helpers.
- `lib/noir.js`: the Neon Noir style (silhouette rig with rim light and lit faces, skylines,
  rain, bokeh, holo panels, grain/letterbox finish, subtitles).
- `lib/doggo.js`: painted dog rig (breeds, fur shading, IK legs, jaw, ears, tail, accessories,
  front-facing head), luxury car, props and translation subtitles.
- `lib/human.js`: painted human rig (side view, angular face, lip sync) used for TJR in the dog episodes.
- `lib/toon.js`: the toon style: one parametric upright dog rig (breeds, ears, build, tails,
  markings, outfits) and a matching human rig for TJR, each drawable from the front, side or back,
  with IK limbs, jaw/mouth, blinks and expressions for animation.
- `lib/dogscene.js`: shared dog-episode scene helpers (camera, bark-driven jaws, poses, rain,
  bricks, scooter, paparazzi, splash).
- `lib/watercolor.js`: the watercolor paper-cut style (painted-fill filters with mottling, hue
  drift, granulation and wet edges; white paper borders with soft shadows; gradients and path helpers).
- `lib/handpaint.py`: the painting engine for the painted-stickman style: clean fills, soft form shading, visible
  brush strokes that follow each surface, steady ink lines and a final grade.
- `lib/paintman.py`: the painted stickman. It covers heads, faces and expressions, natural hair, caps, beanies,
  1920s fedoras, bowlers and kepis, mustaches, glasses, hoodies, lab coats, suits, a police tunic, a prison shirt,
  hands and legs. `lib/plants.py` holds plants and the Venus flytrap.
- `lib/cast.py`: animation for the painted cast. Each character's body and heads are painted once as sprites, then
  posed per frame with IK stick arms, ink hands, props, sways, nods and blinks, with no repainting and no line boil.
- `tools/kokoro_lines.mjs`: one Kokoro voice take per narration line (Node, `kokoro-js`).
- `tools/voicekit.py`: shared voiceover pipeline (Kokoro + Whisper check + timings + mouth envelopes).
- `tools/align.py`: word timings for any narration file (faster-whisper), written as `words.js`.
- `tools/bake.js`: rasterizes a page's static layers to transparent PNGs so slow filters run once.
- `tools/livepic.py`: living-picture toolkit for frame-by-frame animation of still illustrations from
  their own pixels (warps, cut-out sprites over rebuilt backgrounds, blinks and lip-sync, rain, dust,
  glows, drops, camera moves, captions).
- `tools/caption_ocr.py`, `tools/shots.py`, `tools/frame_stats.py`: video study tools: read burned-in
  word-by-word captions with timings (needs `tesseract-ocr`, scipy), detect hard cuts and dissolves,
  and measure per-frame brightness, contrast, colour and motion.
- `tools/render.js`: renders a page to MP4 or PNG stills with Playwright + ffmpeg.
- `tools/sheets.js`: renders the cast model sheets (`cast/sheet.html`) to PNG.
- `tools/synth.py`: numpy instruments, sound effects, foley, dog voices, mixer and reverb.

## Rebuild "How I Got This Car"

Voice models (not committed, too large): Kokoro-82M q8 from the npm package
`kokoro-q8-shards` (join the 6 parts), voices from the `kokoro-js` npm package
(`voices/*.bin`, packed into an `.npz`), and Whisper small for timings from
`@skillninja/shortmovie-telop-model-p0..p3`. Python deps: `kokoro-onnx`,
`faster-whisper`, `soundfile`.

```sh
cd projects/millionaire-story
python voice.py --kokoro kokoro-q8.onnx --voices voices.npz --whisper whisper-small/ --out .
cd ../..
S=/tmp/build && mkdir -p $S
node tools/render.js projects/millionaire-story/index.html $S/video.mp4 --fps 30 --scale 1.5
python3 projects/millionaire-story/music.py $S/music.wav
ffmpeg -y -i projects/millionaire-story/voice.wav -i $S/music.wav -filter_complex \
  "[0:a]aresample=44100,pan=stereo|c0=c0|c1=c0[v];[v][1:a]amix=inputs=2:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5:LRA=11[a]" \
  -map "[a]" -ar 44100 $S/mix.wav
ffmpeg -y -i $S/video.mp4 -i $S/mix.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/millionaire-story.mp4
```

## Rebuild "A Venus flytrap can count" (frame-by-frame)

```sh
cd projects/flytrap-live
python3 ../../tools/align.py voice_main.mp3 words_main.js --whisper whisper-small/ --prompt "$(cat ../flytrap-fact/narration.txt)"
python3 ../../tools/align.py voice_cta.mp3 words_cta.js --whisper whisper-small/
python3 voice.py                                 # joins the two takes -> voice.wav, words.json
python3 edit.py /tmp/video.mp4 --workers 4       # 1610 frames
python3 sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart ../../output/flytrap-live.mp4
```

Needs scipy, opencv-python-headless and the Nunito Black font (`assets/fonts/Nunito-Black.ttf`, OFL).

## Rebuild "Studying can make you dumber"

`voice_goat.mp3` is the creator's ElevenLabs narration ("Goat Stoner" voice), and `voice.wav` and `words.json`
are committed. To redo them, `voice.py` shortens the long pauses between sentences, adds the beat before the
call to action and times every word with Whisper small (`openai-whisper`):

```sh
python projects/all-nighter/voice.py --take voice_goat.mp3     # -> voice.wav, words.json
```

For a stand-in voice without ElevenLabs, run `npm install kokoro-js` in a folder `K`, then
`node tools/kokoro_lines.mjs K projects/all-nighter/lines.json /tmp/takes am_michael 1.3` and
`python projects/all-nighter/voice.py --kokoro /tmp/takes`.

The effects and music are Mixkit recordings that are not committed, because their licenses don't allow sharing
the raw files. Download them into `sfx/`, then paint the sets and props (about 5 minutes, into `art/`, also not
committed), render the frames and the sound, and mix:

```sh
python projects/all-nighter/fetch_sounds.py
python projects/all-nighter/art.py
python projects/all-nighter/edit.py /tmp/video.mp4 --workers 5    # about 1680 frames
python projects/all-nighter/sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/all-nighter.mp4
```

Needs numpy, opencv-python-headless, pillow, scipy and soundfile. Fonts used: Nunito Black, Patrick Hand,
Permanent Marker and Anton (`assets/fonts`).

## Rebuild "The man who sold the Eiffel Tower"

`voice_goat.mp3` is the creator's ElevenLabs narration ("Goat Stoner" voice); `voice.wav` and `words.json` are
committed. `voice.py` tightens the pauses, adds a comic beat before "apprentice salesman" and one before the call
to action, and times every word with Whisper small. The Mixkit recordings and the painted art aren't committed:

```sh
python projects/eiffel-con/voice.py --take voice_goat.mp3      # -> voice.wav, words.json
python projects/eiffel-con/fetch_sounds.py
python projects/eiffel-con/art.py                               # sets and props, a few minutes
python projects/eiffel-con/edit.py /tmp/video.mp4 --workers 3   # about 2060 frames; 3 workers keep RAM in check
python projects/eiffel-con/sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/eiffel-con.mp4
```

Fonts: Anton, Oswald, Nunito Black (`assets/fonts`), plus Georgia, Times New Roman and Courier New from Windows
for the newspaper, the letters and the typed death certificate (Oswald stands in elsewhere).

## Rebuild "Late to class, he solved the unsolvable"

Same steps as the Eiffel Tower video; `art.py` also copies Jax's classroom from `projects/all-nighter/art` (painting
it there first if needed). The chalk maths on the board uses Segoe Print from Windows for its Greek letters.

```sh
python projects/late-genius/voice.py --take voice_goat.mp3     # -> voice.wav, words.json
python projects/late-genius/fetch_sounds.py
python projects/late-genius/art.py
python projects/late-genius/edit.py /tmp/video.mp4             # 3 workers by default, about 1740 frames
python projects/late-genius/sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/late-genius.mp4
```

## Rebuild "Australia went to war with emus... and lost"

Same steps again. The first `edit.py` run paints the cast and the emus (`lib/emu.py`) into `art/cast.pkl`.

```sh
python projects/emu-war/voice.py --take voice_goat.mp3         # -> voice.wav, words.json
python projects/emu-war/fetch_sounds.py
python projects/emu-war/art.py                                  # paddock, dam, track and props, about 5 minutes
python projects/emu-war/edit.py /tmp/video.mp4                  # 3 workers by default, about 1760 frames
python projects/emu-war/sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/emu-war.mp4
```

## Rebuild "Being in love can wreck your focus"

Same steps. `art.py` copies the classroom, the chalkboard and a few props from `projects/all-nighter/art` (painting
them there first if needed). The take was recorded with an old "tag a friend" ending, so `voice.py --end` swaps in the
separately recorded share line, and `fetch_sounds.py` copies the creator's three Pixabay effects from their
Downloads folder (or `--mine <folder>`).

```sh
python projects/love-focus/voice.py --take voice_goat.mp3 --end voice_end.mp3   # -> voice.wav, words.json
python projects/love-focus/fetch_sounds.py
python projects/love-focus/art.py
python projects/love-focus/edit.py /tmp/video.mp4               # 3 workers by default, about 1470 frames
python projects/love-focus/sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/love-focus.mp4
```

## Rebuild "A dead man fooled Hitler"

Same steps. `art.py` also copies the TOP SECRET stamp and the envelope from `projects/eiffel-con/art`.

```sh
python projects/mincemeat/voice.py --take voice_goat.mp3         # -> voice.wav, words.json
python projects/mincemeat/fetch_sounds.py
python projects/mincemeat/art.py                                  # five sets and the props, about 8 minutes
python projects/mincemeat/edit.py /tmp/video.mp4                  # 3 workers by default, about 2040 frames
python projects/mincemeat/sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/mincemeat.mp4
```

## Rebuild "The extra kid in every class photo"

Same steps, plus `photos.py`, which paints the six class photos (about 2 minutes). `art.py` copies the classroom and
the chalkboard from `projects/all-nighter/art`.

```sh
python projects/extra-kid/voice.py --take voice_goat.mp3          # -> voice.wav, words.json
python projects/extra-kid/fetch_sounds.py
python projects/extra-kid/art.py                                   # the hallway and the picture frame
python projects/extra-kid/photos.py                                # the class photos
python projects/extra-kid/edit.py /tmp/video.mp4                   # 3 workers by default, about 1690 frames
python projects/extra-kid/sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/extra-kid.mp4
```

## Rebuild "Two girls fooled Sherlock Holmes's creator with paper fairies"

Same steps. `art.py` paints the sets and props, then `art.py photos` puts together the two fairy photographs from
them and the cast; `shared` copies the envelope from `projects/eiffel-con/art`.

```sh
python projects/cottingley/voice.py --take voice_goat.mp3         # -> voice.wav, words.json
python projects/cottingley/fetch_sounds.py
python projects/cottingley/art.py                                  # five sets, the props and the photos, about 7 minutes
python projects/cottingley/edit.py /tmp/video.mp4                  # 3 workers by default, about 1950 frames
python projects/cottingley/sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/cottingley.mp4
```

## Rebuild "A 14-year-old invented electronic TV while plowing a field"

Same steps. `art.py` paints the sets and props (`art.py shared` copies the classroom and the blackboard from
`projects/all-nighter/art`); `edit.py` paints the cast once into `art/cast/`.

```sh
python projects/teen-tv/voice.py --take voice_goat.mp3            # -> voice.wav, words.json
python projects/teen-tv/fetch_sounds.py
python projects/teen-tv/art.py                                     # six sets and the props
python projects/teen-tv/edit.py /tmp/video.mp4 --workers 3         # about 1790 frames
python projects/teen-tv/sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/teen-tv.mp4
```

## Rebuild "America fooled the Germans with tanks full of air"

Same steps. `art.py` paints the sets and props (`art.py shared` copies the TOP SECRET stamp from
`projects/mincemeat/art`); `edit.py` paints the cast once into `art/cast/`.

```sh
python projects/ghost-army/voice.py --take voice_goat.mp3         # -> voice.wav, words.json
python projects/ghost-army/fetch_sounds.py
python projects/ghost-army/art.py                                  # eight sets and the props, about 8 minutes
python projects/ghost-army/edit.py /tmp/video.mp4 --workers 3      # about 2220 frames
python projects/ghost-army/sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/ghost-army.mp4
```

## Rebuild "Two high school girls proved the impossible"

The 3D look: Blender renders the world for every frame first (a lit picture and a data pass with depth and ink
weight), then `edit.py` finishes the renders and draws the cast. Blender 5.2 with EEVEE on the GPU; 8 samples
(`TP_SAMPLES`) look the same as 16 and render twice as fast. Rendering resumes where it stopped, so it can be split
into ranges or run as two processes at once. `edit.py` paints the cast once into `art/cast/`.

```sh
python projects/teen-proof/voice.py --take voice_goat.mp3          # -> voice.wav, words.json
python projects/teen-proof/fetch_sounds.py
python projects/teen-proof/paint.py                                 # the textures, into art/tex/
python projects/teen-proof/shots.py                                 # the camera for every frame -> track.json
cd projects/teen-proof
TP_SAMPLES=8 blender --background --python world.py -- /tmp/tpr track.json        # about 1936 frames, 1-2 hours
python edit.py /tmp/video.mp4 --renders /tmp/tpr --workers 3
python sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart ../../output/teen-proof.mp4
```

## Rebuild "At 15, a blind kid invented a way to read with your fingers"

Each shot is one still background (the school's from `projects/school3d/school.blend`, the period sets' from
`sets.blend`), so Blender only renders 14 pictures. With ink lines each takes a few minutes; `BG_LINES=0` renders a
quick preview without them for trying camera angles. `edit.py --stills 2.0,30.3` renders single frames to check.

```sh
cd projects/braille-15
python voice.py --take voice_goat.mp3                                   # -> voice.wav, words.json
python art.py                                                           # the cards, into art/
blender --background --python sets.py -- sets.blend                     # the workshop and the Paris classroom
blender --background ../school3d/school.blend --python bg.py -- shots.json /tmp/bgs all 1.0 32
blender --background sets.blend --python bg.py -- shots.json /tmp/bgs all 1.0 32
python edit.py x --renders /tmp/bgs --spots /tmp/spots.json            # every spot the cast stands or sits on...
blender --background ../school3d/school.blend --python check_spots.py -- /tmp/spots.json
blender --background sets.blend --python check_spots.py -- /tmp/spots.json   # ...must say PROBLEMS 0
python edit.py /tmp/video.mp4 --renders /tmp/bgs --workers 3
python sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart ../../output/braille-15.mp4
```

## Rebuild "The new kid was 25"

Every shot is one still background plus an actor pass. Backgrounds with ink lines take a few minutes each;
`BG_LINES=0` and a scale of 0.25 make quick previews, and `MID=1` renders only each shot's middle actor frame.
`edit.py --stills 6.5,32.3` composes single frames to check. Run the three .blend files side by side (three workers).

```sh
cd projects/new-kid
python voice.py --take voice_goat.mp3                                   # -> voice.wav, words.json
python shots.py                                                         # -> shots.json
blender --background --python sets.py -- sets.blend                     # the cell, museum, his room, the field
python fetch_sounds.py                                                  # -> sfx/
for B in ../school3d/school.blend ../university3d/university.blend sets.blend; do
  blender --background $B --python check_spots.py                       # must say PROBLEMS 0
  blender --background $B --python bg.py -- /tmp/nk/bg all 1.0 32
  blender --background $B --python actors.py -- /tmp/nk/act all 1.0 12
done
python art.py /tmp/nk/bg                                                # the cards (the flashback photo needs hall_newkid.png)
python edit.py /tmp/video.mp4 --bg /tmp/nk/bg --actors /tmp/nk/act --workers 3
python sound.py /tmp/mix.wav
ffmpeg -y -i /tmp/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 /tmp/mix_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart ../../output/new-kid.mp4
```

## Rebuild the living-room flipbook

```sh
cd projects/livingroom-live
python3 bodies.py && python3 prep.py          # cut out the bodies and tail, rebuild what's behind them
python3 live.py /tmp/video.mp4 --workers 4    # 270 frames
python3 sound.py /tmp/sound.wav
ffmpeg -y -i /tmp/sound.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 44100 /tmp/sound_norm.wav
ffmpeg -y -i /tmp/video.mp4 -i /tmp/sound_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart ../../output/livingroom-live.mp4
```

Needs scipy and opencv-python-headless. `plate.png` is `source.jpg` cropped to 9:16 (caption band removed) and upscaled to 1080x1920.

## Rebuild "A Venus flytrap can count"

`voice.mp3` is the creator's narration. Re-align it (or a new recording) with Whisper small
(see above), bake the static layers, render, then mix:

```sh
S=/tmp/build && mkdir -p $S && P=projects/flytrap-fact
python3 tools/align.py $P/voice.mp3 $P/words.js --whisper whisper-small/ --prompt "$(cat $P/narration.txt)"
node tools/bake.js $P/index.html $P/baked --scale 1.6 --only sky,far,mid,trees,near,stump,fg
node tools/bake.js $P/index.html $P/baked --scale 1 --only bokeh
node tools/render.js $P/index.html $S/video.mp4 --width 1920 --height 1080 --scale 1
python3 $P/sound.py $S/mix.wav
ffmpeg -y -i $S/mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 44100 $S/mix_norm.wav
ffmpeg -y -i $S/video.mp4 -i $S/mix_norm.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/flytrap-fact.mp4
```

## Rebuild "They Laughed In Class" / "The Side Hustle"

Same models and steps as above, from `projects/class-story/` or `projects/side-hustle/` (their
`voice.py` takes the same arguments; `music.py` reads `voice.js` and `voice.wav`).

## Rebuild "Rags to Riches: Dog Edition" (and part 2)

No voice models needed: `timeline.js` drives both the animation and `music.py`, which
synthesizes every bark, effect and the score into one track. For part 2 use
`projects/dog-story-2/` and `output/dog-story-2.mp4` in the commands below.

```sh
S=/tmp/build && mkdir -p $S
node tools/render.js projects/dog-story/index.html $S/video.mp4 --fps 30 --scale 1.5
python3 projects/dog-story/music.py $S/audio.wav
ffmpeg -y -i $S/video.mp4 -i $S/audio.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/dog-story.mp4
```

For part 3 (`projects/dog-story-3/`), TJR's lines are pre-rendered in `voice.flac`; to regenerate them
run its `voice.py` with the same model arguments as above, then build as for the other dog episodes.

## Rebuild "The Student & The Teacher"

```sh
S=/tmp/build && mkdir -p $S
node tools/render.js projects/tjr-story/index.html $S/video.mp4 --fps 30 --scale 1.5
python3 projects/tjr-story/music.py $S/audio.wav
ffmpeg -y -i $S/video.mp4 -i $S/audio.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output/tjr-story.mp4
```

Preview stills: `node tools/render.js <page.html> <out-dir> --scale 0.5 --stills 1,5,10`.

Requires Node with Playwright + Chromium, Python 3 with numpy, and ffmpeg.
