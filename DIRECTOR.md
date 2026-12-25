# The director's playbook

For whoever plans a video. Your job is only this: **what to show, in what order, how it moves, and what the viewer feels.** The studio looks after
colours, fonts, blur and sound, and the camera and light of `Suspense` and `Parts`. For other scenes you say where the camera looks and how a scene arrives
(`studio/guide.md`); the studio makes it smooth.

## The channel, and the video

| Always the same | Different every time |
|---|---|
| Colours, fonts, the dark stage, light, smoothness, weight and physics, sound quality | The way in and the way out |
| No spoilers. One thing to look at. No scene over 7.5 s | The order of beats, and how each number becomes a thing |
| Core scenes, adapted to the bike | One new signature scene, made for this story |

`plan` compares each video with the last ones in `videos/history.json` and sends back one that opens or ends the same, or reuses more than two special scenes.

## Before you plan

- Only `videos/bullet-650-value` shows the approved quality. Never take another test video as an example, and do not copy that one's pattern either.
- `status <name>` lists what the last videos opened with, ended with, and which signature scenes they used. Avoid those from the start.
- List the clips and pictures you already have. A scene that needs footage nobody has found gets a second idea beside it.
- Then write the plan as one line per scene, before any `plan.json`: words spoken, seconds, template, what moves, what it hands on. Show the user this.
  It is also where a weak script shows. Suggest a change or a `[pause]` to the user; never change their words yourself.
- Put the video's own new ideas in the plan as `"ideas": ["..."]`, in a few words each. They are kept in the history so the next video finds others.
- Before the voice exists, count 2.6 spoken words a second, plus pauses.

## Think in this order

1. **The promise.** One sentence: what will the viewer know at the end that they want to know now?
2. **The questions.** Turn the script into questions. Each scene raises one or answers one. Never answer before it was asked.
3. **The object.** For each fact ask: *what would this feel like if I could touch it?* Write down three ideas and take the one that suits this bike and this moment.
   The first idea is the one every director has: in a test, two of them who never met chose the same two. Cross it out unless it is clearly the best.
   Whatever is drawn keeps true proportions: twice the number is twice the size, bend or count.
4. **The handover.** What does this scene leave on screen that the next one can pick up? A dot, a line, a wheel, a light, a direction of movement.
5. **The rhythm.** Then place loud and quiet.

## A fact becomes a thing

These are to start your thinking, not a list to pick from. A new idea that fits beats all of them.

| Fact | It could be |
|---|---|
| Weight | a balance, a floor that sinks, a fork that dives, a plank that bends, a stand that creaks, someone pushing uphill |
| Power, torque | a race, a rope pulled tight, a gauge that climbs, a hill that gets steeper, tarmac wrinkling under the tyre |
| Price | a gap you could step into, coins filling a tank, what else that money buys, a tag, a receipt that keeps printing |
| Size, seat height | a ruler, a rider's leg, a doorway, a second bike as an outline |
| Time, history | years running back, a road with milestones, a photo ageing, the same bike changing shape |
| Growth, how many | things that fill a country, a crowd that gathers, a line the bike climbs |
| Place | a globe, a route, a postmark, a horizon |
| Comfort, feel | a slow road, breath, vibration that stops |
| A fault | the light goes cold, a part drops out, silence |

**The shape of a good scene:** a gap, the answer on its exact word, a physical reaction (it tips, bounces, bends, settles), a short rest, then it hands something on.
Movement always has a cause. If nothing pushed it, it should not move.

## Core scenes and signature scenes

**Core** scenes belong to the channel. Choose from them freely in any video, usually three to six, and adapt them: `Suspense`, `Reveal`, `Parts`, `Engine`, `Measure`, `BigBehind`,
`PhotoDepth`, `HonestPart`, `Price`, `Footage`. Change the part, the side, the order, the light and what comes before. Never two alike in a row.

**Showing a part.** When the voice names a part, choose by what is said about it:

| The voice | Show |
|---|---|
| gives numbers about the engine | `Engine`: close, the rest dark, figures beside it |
| goes through several parts, or names one in passing | `Parts`, about 1.5 s each, on the exact word |
| stays on one part because it matters: a feature, a change, a surprise | `Parts` with `alone`, which lifts it out of the dark bike, 2 s or more. One or two in a row; if every part is special, none is |
| gives a size | `Measure` |
| says how it feels, sounds or is made | real close-up footage or a photo of that part |
| says what is wrong with it | `Parts` with `alone` and cold `light`, few words |
| does not name a part | no part. Do not point at things nobody is talking about |

A part comes back a second time only if there is something new to say. The point must exist in the bike's rig; if it does not, add it there.
If the part cannot be seen from the side the bike is photographed from, use footage.

**Signature** scenes are remembered, and lose their power when repeated. They are all the others: `CountryMap`, `DotColumns`, `Garage`, `Balance`, `Versus`,
`Weight`, `Race`, `Duel`, `Split`, `Rings`, `YearCount`, `Launch`, `Lowest`. Use at most two from the last video, once each.

**Plain charts** are the old look, and not a free choice. `Bars` is a last resort: compare bikes with `Race`, `Duel` or `Balance`, or a new scene, first. `Curve` is only
for a long trend, about 8 points or more, and not until it has been restyled to match the approved look. For fewer points use `DotColumns` or a new scene.

**New** scenes go in the video's `scenes/index.tsx`. Make at least one, and one for each 3 to 4 minutes of a long video. Two good ones beat five quick ones.
Write beside each what you would show if it does not work out. One idea may run over two lines of the script: make it one scene if it fits in 7.5 s,
otherwise two that share the same picture, which is not a repeat.

**Suspense** is a promise, so keep it. Use it before something worth waiting for: the name, the fault, the winner. 3 to 5 seconds, a real question,
and the next scene begins to answer it. A second, larger question may stay open until later, if the video does answer it. Once in a short video, about once every 3 to 4 minutes in a long one.

## The line the eye follows

- One thing asks for attention at a time. What is new, big and bright wins.
- The next picture begins near where the last one ended, or something crosses the screen and leads the eye there.
- `studio/guide.md` says where each template starts and ends the eye.
- A sentence, its number and its object should lie along one path: usually left to right, or down.
- `check` draws the path in `review/eye.jpg` and lists long jumps and things that arrive together. A note there is a question, not an order.
  A jump can be right when it is meant to surprise.

## Holding people

- **0-3 s:** movement, the bike, a reason to stay. **By 10 s:** the promise. Open a question early and answer it late.
- Change the *kind* of picture often: stage, footage, drawing, data, map. A new picture of the same kind is a small change.
- After a peak, rest. If everything is loud nothing is. Real riding footage with few words is a good rest.
- `energy` (0 to 3) in the plan sets the music. Draw it as a line first: it should rise and fall, never stay flat.
- An empty place may raise a question ("what goes on the other side?"), as long as nothing says who or what is coming.
- **The ending** answers the promise in one picture, then stops. No summary of everything, and no new fact.
- Say the drawback plainly. It is why people believe the rest.

### A long video, 10 to 20 minutes

A long video is not a short one repeated. Build it from chapters of 60 to 120 seconds, each with its own question, one peak and one rest.

- Write one line per chapter first: its question, its feeling, its peak, how it hands over. Get that right before planning any scene.
- One question runs through the whole video. Remind people of it about every 3 minutes, and answer it in the last one.
- Scenes may breathe more: most last 3 to 6 s. Leave a calmer stretch of 8 to 15 s in every chapter: two or three `Footage` scenes in a row, with
  several shots in each.
- Put the best signature scene past the middle, where people leave.
- Plan, check and draw one chapter at a time. `render <name> only:<ids>` draws a finished chapter in the background while the next is planned, and the
  last `render` reuses it.

## The reference

`videos/bullet-650-value` is the quality the user approved. It is a yardstick, **not a pattern**. Do not open its plan while planning. Why it worked:

- The price landed within 4 seconds, behind the bike, so it was a place and not a caption.
- Every rival came in on its own name. The empty side of the balance made people wait for the second bike.
- Weight had weight: the bike dropped, dust rose, the beam overshot and settled, and the sound came at the same instant.
- The dots over India were the same dots that built the graph, so two facts became one story.
- After each loud scene came a quieter one.

Its look is guarded: `node studio/studio.mjs approved bullet-650-value` compares every scene with the approved picture. Run it after any change to the studio.
Save new pictures only when the user has approved a new look.

## The critic

Before the full render, start a separate agent that did not make the plan. Give it `script.md`, `review/storyboard.jpg`, `review/eye.jpg`, this file, and
the storyboard of the reference. Ask it to answer briefly:

1. The three weakest moments, with their times, and why someone would leave there.
2. Anything shown before it is said, or that needs more time to be read.
3. Is it as clear, smooth and surprising as the reference? Is it **too much like** it, or like the last video?

It judges quality, not likeness. Fix what is right, and tell the user what you left and why.

## After it is published

When the user brings the retention graph, match each drop to its scene, and add what was learned here in one line. Facts from viewers outrank everything above.
