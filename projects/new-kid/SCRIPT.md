# "The new kid was 25" (true crime, 1985-1993)

A Zaxschool true-crime short (about 65-70 seconds, vertical), the first in the serious tone the user asked for on
2026-11-26: "lets try a horror true crime or incident story. so change the tone of goat stoner into something
serious and remove fucking share this to your friend outro". It ends on the story's last fact, with no call to action.

The cast is in the look the user picked, design 15 (retro), with a body shape for each person ([cast3d](../../lib/cast3d.py),
`style='retro'`). The man is shown as a cartoon, with his real name only at the end. The Yale student who recognized
him is a private person, so she isn't named.

## Narration

The narration is read by the creator's ElevenLabs voice "Goat Stoner" in a serious, low-key read. Years are typed as
words so the voice reads them right.

| # | Line | Source check |
|---|---|---|
| 1 | In nineteen eighty-five, a new kid showed up at Palo Alto High. He said he was sixteen. He was twenty-five. | Wikipedia: in September 1985 he was "now 25 years old" (born October 22, 1959; PAW: born 1959); he enrolled at Palo Alto High School as a 16-year-old (PAW: "a sixteen-year-old self-educated orphan") |
| 2 | He called himself Jay Huntsman, an orphan from Nevada. | PAW: "a sixteen-year-old self-educated orphan from a Nevada commune"; Wikipedia and PAW: the name "Jay Mitchell Huntsman" |
| 3 | Weeks later, he ran the fastest time at a huge race at Stanford. | Wikipedia: on October 7, 1985 he ran the Stanford Invitational cross-country meet, "ran far ahead of the field"; PAW: he "posted the fastest time" (unofficially); Crimson: "the largest high school cross-country meet in the nation" |
| 4 | But a reporter looked him up... and found the real Jay Huntsman had died as a baby. | Wikipedia: a reporter for the Peninsula Times Tribune "uncovered Hogue's identity theft"; he "stole the identity of a deceased infant"; Crimson: "The real Jay Huntsman had died as an infant in 1969" |
| 5 | So he disappeared. | Wikipedia: "Hogue left town"; PAW: "he skipped town"; Crimson: "forcing him to leave Palo Alto" |
| 6 | In nineteen eighty-eight, Princeton accepted a self-taught ranch hand from Utah named Alexi Santana. | PAW: Princeton "admitted him in the spring of 1988" as "a self-educated ranch hand from Utah"; the alias "Alexi Indris-Santana" (Wikipedia, PAW) |
| 7 | He asked to start a year late, to care for his dying mother. Really, he was in a Utah prison. | Wikipedia: he "deferred admission for one year, telling Princeton his mother was dying"; PAW: the deferral was "to serve a prison sentence in Utah"; Wikipedia: for "possessing stolen bicycle equipment" |
| 8 | Then he joined Princeton's track team, got good grades, and got into an elite club. | Wikipedia: "a member of the track team, and was admitted into the Ivy Club"; PAW: "a serious student with good grades" |
| 9 | Then, at a track meet in nineteen ninety-one, a Yale student recognized him. She'd gone to Palo Alto High. | PAW: "At the Harvard-Yale-Princeton track meet, on February 16, a senior at Yale recognized Hogue from his 1985 fraud"; Wikipedia and Crimson: she had known him at Palo Alto High |
| 10 | Ten days later, police pulled him out of a geology lab. He was thirty-one. | PAW: "On February 26" police "arrested him" "at his Tuesday afternoon geology lab" and "Hogue, now thirty-one"; Wikipedia: "On February 26, 1991, Hogue was arrested in class" |
| 11 | And it still wasn't over. He got a job at a Harvard museum... and gems and minerals worth fifty thousand dollars went missing. They turned up in his home. | Wikipedia and Crimson: a part-time cataloguer at the Harvard Mineralogical Museum (1992); Wikipedia: "gems, mineral specimens, microscopes, and other items worth $50,000 had disappeared"; Crimson: the May 10, 1993 search of his Somerville home found "the gems" |
| 12 | His real name: James Hogue. | Wikipedia, PAW, Crimson: James Arthur Hogue |

That's about 175 words, roughly 65-70 seconds at a serious pace.

**On screen:** "Palo Alto High School, 1985", "Stanford, Oct. 1985", "Princeton University, 1988",
"Harvard-Yale-Princeton meet, Feb. 16, 1991", "Arrested: Feb. 26, 1991", "Harvard Mineralogical Museum, 1993",
and at the end "James Arthur Hogue".

## Left out on purpose (the sources disagree)

- The financial aid amount ($22,000 or $40,000) and the jail time (nine months or almost a year).
- Whether he officially won the Stanford race. The PAW says he ran "unofficially", so the script says "the fastest
  time".
- How long he stayed in Palo Alto after the reporter's story.
- The name of the Yale student, who is a private person.
- Whether the Harvard job came before or after his Princeton jail time.

## Sources

- Wikipedia, James Hogue: https://en.wikipedia.org/wiki/James_Hogue
- Princeton Alumni Weekly, "The Strange Case of James Arthur Hogue" (2018, with the April 3, 1991 article):
  https://paw.princeton.edu/article/strange-case-james-arthur-hogue
- The Harvard Crimson, "A Jewel Heist at Harvard" (2018): https://www.thecrimson.com/article/2018/5/22/1993-jewel-heist/
- Deseret News, "All the lies crash down on impostor" (1991): https://www.deseret.com/1991/3/1/18908170/all-the-lies-crash-down-on-impostor/

## Shots (as made, `shots.py`)

| Line | Shot | Where | Who and what |
|---|---|---|---|
| 1 | hall_newkid, hall_sixteen, hall_25 | the school hallway, morning (Palo Alto High) | the new kid walks in past Kenji, Maya and Benny; "16 HE SAID"; close on his face, the red AGE 25 stamp |
| 2 | class | room 104 | he stands at the front by Mr. Hale: "JAY HUNTSMAN, 16", "AN ORPHAN FROM NEVADA" |
| 3 | race | the field set's cross-country course (Stanford) | he runs at the camera through the red FINISH banner, far ahead of two runners, a crowd along the ropes |
| 4 | reporter | the school office at night | a reporter at a typewriter under a desk lamp; the record of the real Jay Huntsman's death |
| 5 | vanish | the hallway at night | he walks away into the dark; fade out |
| 6 | princeton | Zaxford University's quad (its "Zaxford" branding taken out) | "Alexi" walks up to the main hall; the acceptance letter, the ALEXI SANTANA tag |
| 7 | dorm, cell | a dorm room at night; the Utah cell | he writes the letter asking to start a year late; then he's behind bars |
| 8 | track, library | the field set's running track; the university library | the Princeton team comes down the straight, him in front; reading between the shelves |
| 9 | meet, stare | the school gym | the Yale student watches him across the gym; close on her face, her memory of Palo Alto High |
| 10 | arrest | the school lab (a geology lab) | the police come up the aisle behind him; hands up; "31" |
| 11 | not_over, museum, museum_empty, home | the hallway at night; the museum set; his room | Jax: "And it still wasn't over"; him walking past the gem cases; the empty case and "$50,000"; the gems in a box on his table |
| 12 | name | the hallway at night | close on his face; JAMES ARTHUR HOGUE; fade out |
