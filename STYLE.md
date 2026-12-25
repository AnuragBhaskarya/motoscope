# Motoscope style and system

The look was approved by the user on 25 December 2026 with `videos/bullet-650-value`. `DIRECTOR.md` says how to plan a video in it.

Reference: "2027 Cruisers Made for Comfort, Not Showing Off", Motorfiled, 12:38, 16:9,
https://www.youtube.com/watch?v=sSQJgv6_XRs. Times below point into that video.
We copy its approach and pacing. We do not copy its logo, name, script or artwork.

## 1. What the reference does

### Numbers

| Measure | Value |
|---|---|
| Structure | 17 s intro, 7 bikes at 98-126 s each (average 106 s), 15 s ending |
| Visual changes | about 180, one every 4 s on average (estimated by software) |
| Hard cuts | almost none; nearly everything is a dissolve of about 0.6 s |
| Dark studio and graphic scenes / bright footage | roughly two thirds / one third |
| Narration | 163 words a minute, 13 words a sentence |
| Loudness | -19.4 LUFS, range 2.2 LU, so it is even from start to end |
| Nearly frozen holds over 1.5 s | about 108, adding up to 350 s (46% of the video) |

The music and sound effects were not judged by ear.

### The look

- One dark "studio": brushed metal wall, soft light from above, floor line, faint reflection, warm glow behind the bike.
- A clean side-on cutout of the bike is the main character. It stays; the graphics around it change.
- A second world for history: brown grunge wall, tilted printed photo, large year.
- Off-white text, burnt orange accent (about `#c37232`), pale gold hairlines. Colour comes from the bikes.
- Heavy condensed capitals for text, small wide-spaced sans for units.
- Always on screen: the countdown number at top left and the channel logo at top right.
- Labels are 2-5 words that sum up the line. They are not subtitles.

### The pattern for one bike

| # | Beat | Job | Example |
|---|---|---|---|
| 1 | Number card | reset attention | 17, 124 |
| 2 | Hook: history, rider's problem, or a scene | a reason to care before the name | 20-35, 127-139, 533-545 |
| 3 | Reveal | light sweep, badge, name types on | 35-38 |
| 4 | Real footage and close-ups | proof that it is real | 39-48, 69-78 |
| 5 | Main measurement | the number that matters to this viewer | 81-88 |
| 6 | Engine | engine lit, rest dimmed, moving pistons | 61-68 |
| 7 | Features | labels tied to parts, or close-ups | 144-151, 689-704 |
| 8 | "The honest part" | builds trust; in all 7 bikes | 78-100 |
| 9 | Price | swinging tag | 101-109 |
| 10 | Verdict: "For me..." | in all 7 bikes, over riding footage | 109-119 |
| 11 | Tease the next one | black outline and next number | 119-124 |

Order changes slightly between bikes. Number one is also teased at 15, 218 and 425 so people keep watching.

### Why it works

Every number becomes an object: height is a ruler, weight is a scale, price is a tag. That is the idea to keep.

## 2. Where we beat it

| Weakness seen | Our rule |
|---|---|
| Long frozen holds, up to 12 s (709-722) | Something meaningful changes at least every 2.5 s |
| The bike dissolves into itself, giving double images (90, 163, 410) | One bike stays on stage and moves between scenes, with no dissolve |
| Always the same flat side view | Camera moves in to the part being discussed, with depth between layers |
| Same measuring scenes, same order, 7 times | At least 2 variants per template, never the same one twice in a row |
| Bikes are never compared visually | Earlier bikes return as ghost outlines at true scale |
| Counters overshoot and show false numbers: 685 lb for a 536 lb bike (90) | Needles may overshoot, printed numbers may not |
| Bikes and prices are only said, never charted | Smooth charts in our own look, with the bike in them and slow footage behind |
| Units and captions are tiny | Minimum text height 28 px at 1080p |
| Graphics cut off or colliding: pistons at the card edge (64), two labels overlapping (608), target floating above the seat (148) | Anchors and automatic layout checks |
| Moves that slow to a stop, then cut | A move is at its fastest when the picture changes, and the next one carries it on |
| Long time in one kind of scene | No scene over 7.5 s, most 2-5 s, and the kind of picture changes: stage, footage, drawing, map |
| Things are on screen before they are said | Nothing appears before its word. Suspense, then the answer |
| Flat energy | Each bike gets a quiet moment, a peak, and one surprise scene |

Kinetic ideas to add: exploded cutout layers, the bike passing in front of huge type, footage playing inside
letters or the bike outline, cutout collage for history, match cuts from a cutout to the same angle in real
footage, tyre-track and light-trail wipes, speed ramps, sound-reactive engine lines.

## 3. System: fixed rules, free choices

| Layer | Who may change it | Contents |
|---|---|---|
| **Locked** | only with the user's agreement | colours, fonts, text sizes, safe areas, motion curves, sound levels, fact rules |
| **Templates** | agent picks and fills; new variants welcome | scenes below, each with checked inputs |
| **Free** | agent, for every video | hook, order of beats, camera, metaphors, and 1-3 custom scenes made for that video |

A custom scene that works in two videos becomes a template. That is how the library grows.

### The bike rig (what makes templates adapt)

Each bike cutout gets a small file of points: wheel centres, ground, seat, tank, engine, bars, pegs, headlight,
exhaust, and an engine mask. Templates attach to "seat" or "engine", never to pixel positions, so one template fits any bike.
The published wheelbase gives real inches per pixel, so rulers and comparisons are true to scale.

### Templates, in build order

| Template | Inputs | From |
|---|---|---|
| `Stage` | bike rig, camera, light | whole video |
| `Reveal` | badge, name, year | 35 |
| `Footage` | clip, label, credit | 39 |
| `Measure` | value, unit, part, optional comparison | 81 |
| `Engine` | layout, size, power, torque | 61 |
| `HonestPart` | drawbacks with evidence | 80 |
| `Price` | price, market, extras | 102 |
| `Weight` | value, unit, note | 90 |
| `YearCount` | from, to | new |
| `Curve`, `Bars`, `Versus`, `Race`, `Balance` | values from `facts.json` | new |
| `CountryMap`, `DotColumns` | a map from `tools/mapmaker`, yearly values | new |
| `BigBehind`, `Duel`, `Split`, `PhotoDepth`, `Garage`, `Rings`, `Launch`, `Lowest` | see `studio/guide.md` | new |
| later: `NumberCard`, `History`, `Tease`, `Title`, `Rider`, `Callouts`, `Quote`, `Checklist`, `Ending` | | 17, 20, 119, 9, 128, 146, 560, 4, 743 |

### Checks

Automatic now, with `plan`, `check` and `watch.py`:

1. Every number on screen is in `facts.json` and has a source.
2. Every clip and picture exists, has a recorded source, and is long enough for its slot.
3. No text is too small, clipped, colliding, or shown too briefly to read.
4. No frozen stretch over 2.5 s, no black flash at a cut, and no template twice in a row.
5. No large picture racing for more than 0.7 s, and no hidden cut inside a clip.
6. No move that stalls before a change, no hard cut by accident, and no repeated frames in footage (`joins`, `watch.py`).
7. No picture enlarged more than 1.4 times.
8. No spoilers: no name, number or bike on screen more than 0.4 s before it is first said.
9. No scene longer than 7.5 s without a written reason.

Still done by eye: that a picture shows the right bike and colour, and that graphics land on the spoken word.

## 4. How a video is made

| Step | Result | Who checks |
|---|---|---|
| 1. Brief | viewer, promise, bikes, length | user |
| 2. Research | `facts.json` | automatic |
| 3. Script | `script.md` | **user** |
| 4. Voice | the user's mp3, with awkward silences shortened, and the time of every word | user hears about anything odd |
| 5. Plan | `plan.json`: every scene, template, inputs, trigger words | automatic |
| 6. Assets | clipfinder and picfinder results, bike rigs | agent looks at each one |
| 7. Storyboard | one still per scene | **user** |
| 8. Render | scene by scene, unchanged scenes are reused | automatic, then agent watches it |

Voice comes before the plan because word times drive every animation.
Scene-by-scene rendering matters on this computer (4 threads, 7 GB memory, no separate graphics card).

## 5. Folders

```
studio/                 shared Remotion project: theme, templates, checks
videos/<name>/
  brief.md
  facts.json
  script.md
  plan.json             includes the style version, so old videos can be rendered again
  assets/clips/         from clipfinder
  assets/pictures/      from picfinder
  assets/maps/          from mapmaker
  assets/audio/         voice, word times, music
  assets/index.json     library id of each clip and picture, and its file
  bikes/                one rig file per bike
  scenes/               custom scenes for this video only
  review/               storyboard and check results
  out/                  finished video
```

Remotion is installed once in `studio/`, not once per video. One command would create the video folder and refuse to
overwrite an existing one. Another would report which step a video is at, so any new agent can continue it.

## 6. Still to decide

- Channel name, logo, and whether to keep orange and gold or choose our own accent colour.
- Music the user is allowed to publish, and real sound effect recordings if wanted. Both have a place ready.
- Units and market: US (inches, pounds, dollars) or India (mm, kg, rupees).
- Remotion is free for individuals and companies of up to 3 people; larger ones need a paid license.
