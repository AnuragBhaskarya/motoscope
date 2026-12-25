# Using the studio

It turns `videos/<name>/plan.json` into a video. Work in this order. Every command prints JSON with `ok`.

| Command (`node studio/studio.mjs ...`) | What it does |
|---|---|
| `new <name>` | makes the folders for a video; never overwrites one |
| `status <name>` | says which steps are done and which is next |
| `voice <name> <file.mp3>` | shortens awkward silences and finds the time of every word. See below |
| `plan <name>` | turns cues into seconds and checks facts, sources and clip lengths. Takes a moment, so run it often |
| `stills <name> 3.5 8 12` | a few moments as pictures. **Look at them** |
| `joins <name>` | every frame around each change of picture, small, with its movement measured. Add times to check only those; any moment works. **Look at `review/joins.jpg`** |
| `check <name>` | storyboard, plus a search for small, clipped, colliding or too-short text. **Look at the storyboard** |
| `approved <name>` | compares every scene with the look the user approved. Run it after changing the studio |
| `tune <name>` | measures the fastest settings for this computer. `setup.sh` runs it |
| `sound <name>` | music and sound effects under the voice. `render` does this by itself |
| `render <name>` | the video, with motion blur on fast frames; scenes that did not change are reused. `draft` leaves the blur out, `only:<id>,<id>` makes some scenes, for example a finished chapter |

`plan` compares the video with earlier ones in `videos/history.json`. `"may_repeat": "reason"` in the plan allows a repeat, and `"demo": true` keeps a test out of the history.

`check` also says where the eye goes: read `eye.look_at` and look at `review/eye.jpg`.

Then run `.venv/bin/python studio/python/watch.py videos/<name>/out/video.mp4`, and look at frames from the video itself.

## The voiceover

Put the script in `script.md`, one numbered line per thought, and run `voice`. The recording is never changed; a copy is kept beside `voice.wav`.

- A pause may be longest between topics (**leave a blank line in `script.md`**), then between lines, sentences, and commas. Only longer pauses are
  shortened, and one that was very long stays a little longer. Words are never cut.
- `[pause]` in the script keeps a pause exactly as recorded. `[pause 1.2]` makes it that long.
- Read `please_check` and tell the user about it: lines said twice, words that differ from the script, sounds that are not words. It never removes them.
- `words_same_after_editing_%` compares the words before and after. Below 93 it fails.
- Without a `script.md`, one is written from the recording. Correct it, then run `voice` again.
- Cues in the plan follow the words, so a new recording moves every animation with it. Run `plan` again.

No recording yet? `studio/.speech/bin/python studio/python/temp_voice.py videos/<name>` reads the script aloud and does the same.

## Sound

Every template makes its own sounds, at the right moments and never twice exactly alike, so a plan normally says nothing about them.

- `"sounds": [{"sound": "hit", "at": "3:Bullet"}]` in a scene replaces them; `"sounds": "none"` silences it. A scene made for one video needs its own list,
  or a line in `MOMENTS` in `sound.py`. Names: whoosh, soft, hit, boom, thump, tick, glint, rise, fall.
- Real recordings go in `studio/sounds/` and are listed in its `index.json`: `{"hit": [{"file": "hit-1.wav", "license": "...", "source": "..."}]}`. They replace the made ones.
- Music: `"music": {"file": "assets/audio/track.mp3", "license": "...", "source": "...", "at": "3:Bullet"}`. The strongest moment of the track lands on `at`
  (the reveal, when left out). `plan` refuses music without a license. Without music a stand-in is made.
- `"energy"` in a scene sets how full the music is, 0 to 3. The honest part is 0 and the reveal is 3 by default.

## Writing plan.json

- **Times are cues:** `"5:46"` is when line 5 says "46", `"5"` is the start of line 5, and `+0.2` or `-0.1` can follow. Plain seconds also work.
- **Numbers are facts:** write `{"fact": "price"}`. A digit in any label must also be in `facts.json`.
- **Files are ids:** `clip:c959e4963` or `pic:i89f28d6f`, listed in `assets/index.json` as id -> file. Add each one when you save it.
- **Camera:** `{"at", "focus", "zoom", "on"}` puts a bike point at a place on the 1920x1080 screen. The bike never dissolves; it moves.
  Zoom is in stage units: the wheelbase is 600 wide for every bike. `plan` refuses a zoom that enlarges the picture more than 1.4 times.
  To get closer than that, join to real footage of the part. Start a move 0.2-0.4 s before the scene, while the old text leaves.
- **Joins:** a scene, and every shot after the first, says how it arrives: `"join": {"type": "through", "dur": 0.2}`.
  It begins `dur` early and is complete on its cue. See below.
- **Light:** `bike`, `room`, `rim` from 0 to 1. `cool: 1` turns the room cold.
- A scene ends where the next one begins.
- **No spoilers.** A name, number, bike or bar comes on screen on the word that names it, never before. Do not show empty rows or a
  rival waiting at the side, and do not let a title give the answer away. Until the word comes, show something that raises the question.
  `check` compares the first moment of every text with the first time it is said, and allows 0.4 s. In your own scene, put
  `data-says="Kawasaki"` on a picture so it is checked too.
- **No scene over 7.5 s**, and most between 2 and 5 s (3 to 6 in a long video). `plan` refuses longer ones. `"long": "reason"` allows an exception.
- **The first 3 seconds** need real movement, the bike, and the first number or claim. Never open on an empty or waiting screen.
- **The faster something moves, the smaller it must be.** Large type and pictures move slowly. Only small things may race.

## Joins

| Type | Use it for |
|---|---|
| `through` | going closer or onward: the old picture speeds up towards us and the new one carries the movement on. `origin` is the point to fly at, `amount` how far (0.9 is strong, 0.6 mild) |
| `pull` | landing on something: the new picture settles back from close up |
| `fade` | a change of mood or time, 0.3-0.4 s |
| `wipe` | a new chapter; `Footage` scenes only |

Stage scenes that follow each other need no join: the camera carries them. Never end a scene with a camera move that finishes before the
change. It slows to a stop and looks stuck.

## Clips

Clips are rebuilt with evenly spaced frames, because many are stored with repeated ones that look like stutter. This happens once per shot, in `assets/clips/smooth`.
`rate` is a speed, or `[[seconds, speed], ...]` for a smooth change. For an old photo that was filmed, use `"still": seconds` to take one clean frame.
Approve each new clip in clipfinder, or its source stays unknown.

## Templates

| Name | Needs | Notes |
|---|---|---|
| `Footage` | `shots`: `src, at`, and optional `from, rate, still, join, zoom, origin, label, labelAt, credit` | the first shot starts with the scene; each lasts until the next |
| `Reveal` | `kicker, name, number, at, nameAt` | name stands behind the bike, so keep the bike low. `"leave": 0.3` when another stage scene follows |
| `Suspense` | `at, words` (`text, at`, and `hot` for the orange one), `lampAt` | the bike in the dark, a question, then the headlight wakes. The next scene answers it. Camera and light are automatic |
| `Parts` | `parts`: `part, text, at`, optional `note, side, zoom, alone` | goes from part to part, lights it and names it. `"alone": true` lifts the part out of the bike while the rest goes dark; it needs an outline in the bike's file (engine, tank, headlight and exhaust on the Bullet 650). Give a lone part 1.9 s or more. `part` is a point of the bike rig. Camera and light are automatic. About 1.5 s each |
| `Engine` | `title, figures` (`value, label, at`) | keep the engine left of x=700. The moving pistons are for a twin |
| `HonestPart` | `words` (three) | bike to the right |
| `Measure` | `label, value, unit, valueAt, to` | uses the bike's real scale. Inches only for now |
| `Weight` | `value, unit, hitAt, note, noteAt` | number behind the bike |
| `Price` | `label, value, valueAt, extra, extraAt, small` | bike to the left |
| `YearCount` | `from, to, at, stopAt` | years pass while the number stays in place |
| `Curve` | `title, sub, points, stops, marks, drop, credit, shots` | **old look: not until it is restyled.** A long trend, about 8 points or more. The bike rides the line. `stops` say which point is reached on which word. `marks` print a value; `"align": "side"` for the last one |
| `Bars` | `rows, sets, gap, credit, shots` | **old look: last resort.** Use `Race`, `Duel` or `Balance` first. 2-3 bikes. A second set turns the same bars into another measure. `gap` shows a difference |
| `Versus` | `bikes, names, values, unit, valueAt, gap, shots` | two bikes at true scale on a balance. List both in the plan's `bikes` |
| `BigBehind` | `text` or `value, prefix`, `at, size, x, y, small` | one huge word or price rises behind the bike |
| `Duel` | `rival, says, name, own, price, gap, gapAt, rivalAt` | the difference lands first, then the rival rolls in on its name. Our bike at x=505 |
| `Split` | `sides` (two: `small, text, at`), `shots` (one plain, two with `"side": 0` and `1`) | two sides of a question. Give every shot an `until` |
| `Race` | `title, titleAt, unit, rows` (`bike, says, name, at, valueAt, value`), `credit` | bars pulled out by the bikes. A row exists only once it is named. 2-3 rows |
| `Balance` | `title, titleAt, bikes, names, says, enterAt, values, valueAt, unit, gap` | like `Versus`, but each bike drops on when it is named |
| `PhotoDepth` | `shots` (the last is a photo), `layer, name, nameAt, says, steps` | numbers between a photo and its bike. Make `layer` with `studio/python/layer.py` |
| `Garage` | `bike, at, pushAt, text, textAt` | a door opens and a heavy bike is pushed |
| `Rings` | `n, at, step, text, textAt, shots` | a promise in years, one ring each |
| `CountryMap` | `map, at, swarmAt, number, numberAt, landAt, place, pinAt, pin, pinNote, what, unit, credit`, optional `who, whoAt, rider` | our bike rides on the globe (`rider`), then globe to country. Needs a map from `tools/mapmaker` with dots |
| `DotColumns` | `points, per, title, titleAt, firstAt, fillAt, rideAt, credit` | right after `CountryMap`: its dots become the graph. `per` is what one dot stands for, the same as on the map |
| `Launch` | `bike, says, words, goAt, name, nameAt` | acceleration; the bike leaves the picture |
| `Lowest` | `small, text, textAt, rows, rowsAt, note, shots` | an ending that sums up prices named before |

### Where things sit, for the line the eye follows

The screen is 1920x1080. On the stage, the camera's `on` puts the bike where you want it.

| Scene | Eye starts | Eye ends |
|---|---|---|
| `Suspense` | words, top left | headlight, right of the middle |
| `Reveal` | name, top left | number, top right, with the bike under it |
| `Parts` | the part, about x 680 (or 1240 with `side: left`) | its name, on the other side |
| `Engine` | engine, left | figures, right, from x 1176 |
| `Price` | bike, left | the tag, right, from x 1080 |
| `BigBehind` | wherever `x`, `y` say | the same place |
| `Duel` | our price, left | the rival, right |
| `Split` | left half | right half |
| `Balance` | title, top left; our bike, left | second bike, right |
| `Race`, `Bars` | title, top left | end of the last bar, right |
| `Curve` | first point, left | last point, right |
| `CountryMap` | globe, middle | country name, left, with the country beside it |
| `DotColumns` | title, top left | last column, right |
| `YearCount`, `Rings`, `Garage` | middle | middle |
| `Lowest` | words, top left | rows under them |

### How long, and which one

- Shortest that worked: `Reveal` 1.3 s, `Rings` and `YearCount` 2.1, `Garage`, `Measure` and `Lowest` 2.5, `Launch` and `BigBehind` 3.4, `Suspense` 4,
  `Engine`, `Split` and `Duel` 4.1, `DotColumns` 4.4, `CountryMap` and `Race` 5.7, `Balance` 5.9. `PhotoDepth` with two numbers took 7.
- One weight: `Weight`. Two, each named in turn: `Balance`. Two, both known already: `Versus`.
- One price: `BigBehind` (loud) or `Price` (a tag beside the bike). The difference between two: `Duel`.
- `Reveal`: `number` is the orange part of the name. `Price`: `extra` is a second line on the tag's side, `small` the fine print.
  `PhotoDepth`: `layer` is the bike cut out of the same photo, `steps` the numbers in order (`value, prefix, unit, at`).
- A number we worked out (a gap, a rounded value, what one dot stands for) needs its own entry in `facts.json`, with the sum in `note`.
- Our own bike is never a spoiler. A rival is, until it is named. When its name is the last word of a line, show only a shape or a light before it
  and suggest a `[pause]` after it.

### Handing over

These work today:

- **Stage to stage:** no join. The camera carries the same bike on, so end near the point the next scene looks at.
- **`through` at a point:** `origin` flies into a wheel, a lamp or a number, and the next picture opens from there. This is the usual way between unlike scenes.
- **The same place:** the last thing on screen and the first new thing share a spot.
- **`CountryMap` to `DotColumns`:** the dots themselves travel.

A shape that turns into another shape (a lamp into a ring, a trail into a line) is **not** built in. To have it, make both parts one scene in the video's
`scenes/index.tsx`, or build one scene that begins with the shape the last one ended on, at the same place and size.

### Showing data

- One question per chart, and the title says what is measured. Our bike is orange; everything else is grey.
- Only real values: every point is in `facts.json` as a list with a source. No curve through guesses. Bars start at zero.
- Never mix two kinds of figure in one chart (yearly and monthly, home sales and total sales).
- `shots` play behind the chart, dark and out of focus. Use slow footage of the same bike (`rate` 0.35-0.6).
- The title and the numbers change on the same word.
- Dark, calm chart scenes need bright or moving ones between them.

For something new, write a scene in the video's `scenes/index.tsx`. Every video needs at least one.

## A new bike

Save a square side view facing right with `picfinder --no-bg`, in the colour sold in that market, at least 1400 px wide. Look first at the maker's own
page for that market: its feature or "hotspot" picture is often a large, clean cutout. Put its id in `picture`. Copy
`videos/bullet-650-test/bikes/bullet-650.json`, set its points and outlines in cutout pixels (`engine_mask`, and `part_masks` for every part that may stand alone; follow the
edge closely, zoomed in with a grid), then run `studio/python/prep_bike.py videos/<name> <bike-id>`.
`seat_in_from_picture` should be close to the published seat height; if not, the axle points are wrong.
