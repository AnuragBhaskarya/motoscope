# Lessons

Read this before changing the studio or making a video. When something goes wrong and is fixed, add a row.
A check is better than a note, so add one wherever a computer can see the problem.

## Movement

| Problem | Cause | Fix | Caught by |
|---|---|---|---|
| Zoom looked stuck before a cut | the move slowed to a stop, then the picture changed | the picture changes while the move is fastest: use a `join` | `joins`, `watch.py` |
| Footage stuttered | clips stored with repeated frames (25 fps saved as 30) | clips are rebuilt with even frames (`retime.py`) | `watch.py` |
| Ghost beside moving parts in rebuilt clips | two frames were mixed where the background was uncovered | take the frame whose spot really moves as assumed | by eye: look at one frame of slowed footage |
| Filmed old photo shook | the source is a still that was shaken about 8 times a second | `"still": seconds` | `watch.py` |
| Year scroll was uncomfortable | huge numbers crossed five screen widths per frame | small number that counts in place; only a small marker travels | `watch.py` (`too_fast_at`) |
| Movement looked choppy | each frame was perfectly sharp | motion blur on fast frames only, so still text stays sharp | by eye |
| A word popped on in one frame | background finished darkening before the word came | overlap the two | `joins <name> <seconds>` |

## Picture

| Problem | Cause | Fix | Caught by |
|---|---|---|---|
| Bike looked soft | a 926 px cutout enlarged 5 times | cutouts of 1400 px or more, enlarged 1.4 times at most; real footage for closer views | `plan` |
| Black flash in the fly-through | Chrome stops drawing text taller than about 14,000 px | limit the zoom on text | `watch.py` |
| One black frame at a cut | times fell between two frames | all times snap to whole frames | `watch.py` |
| Black under a wipe | the old scene was removed too early | it stays underneath until the wipe ends | `watch.py` |
| Black gap at the end of a shot | the clip was shorter than its slot | clip length is checked | `plan` |
| The first seconds of a chart were empty | the line started too slowly | the bike is on the line from the first second | storyboard |
| Text cut off, hidden or colliding | sizes were guessed | text boxes are measured on the real picture | `check` |
| Faint square in the middle of dark scenes | the grain picture was 512 px and did not repeat | it repeats over the whole frame | by eye: brighten a dark still |
| Wrong moment shown in blurred frames | Remotion's `Freeze` cannot go past the end of its composition | that composition is as long as the video | compare a blurred frame with its neighbours |
| A shot behind the charts jumped to a crowd | the saved clip holds three shots, and slowing it down ran into the next one | use the part between the cuts | `plan` refuses a clip part that contains a cut |
| Wrong colour of bike | the sharpest picture was a colour not sold in that market | check the maker's page for that market first | by eye |

## Sound and words

| Problem | Cause | Fix | Caught by |
|---|---|---|---|
| A word was mumbled in the stand-in voice | the generated take was unclear | record again until it is understood | `temp_voice.py` |
| One wrong word moved all later times | words were matched by position | match what was heard to the script, and share the time where they differ | `voice` |
| Words seemed to start in the silence before them | the recogniser stretches a word across a pause | each word is moved to the sound it belongs to | `voice` |
| Spoken numbers got too little time | "7,799" is short in writing and long in speech | a number lasts until its last sound | `voice` |
| A repeated start was missed | the best speech model tidies stumbles away | a simpler model listens too | `voice` (`please_check`) |
| Title said "torque" while prices still showed | title and numbers changed on different words | both change on the same word | by eye |

## Keeping people watching

| Problem | Cause | Fix | Caught by |
|---|---|---|---|
| Things were on screen before they were said | rows, names and titles came in with the scene | each one enters on its own word; no empty rows, no waiting rivals | `check` (Spoiler) |
| The start was boring | it opened on an empty chart and a slow build | open with real riding, the bike and the price within 4 s | by eye |
| Too long in one place | one chart carried several lines of the script | a new scene per thought, 7.5 s at most, and a different kind of picture | `plan` |
| Two chart scenes felt unrelated | each was built from nothing | carry the objects over: the map's dots become the graph's columns | by eye |
| The map lost its words in one frame | the words stopped when the next scene began | they fade out before the map moves on | `joins` |

## Computer

| Problem | Cause | Fix | Caught by |
|---|---|---|---|
| Render stopped: disk full | Remotion leaves a copy of the video folder in `/tmp`, which is memory here | temporary files go to `/var/tmp` and are removed | |
| Chrome would not start | its temporary path was too long | keep that path short | |
| A render took many times longer | footage rebuild, speech and sound ran beside it and memory ran out | while a render runs, do only light work such as writing | |
| New clip had "unknown source" | it was not approved in clipfinder | look at the check image, then `approve` | `plan` |
| India was missing from one frame, but not the next time | the picture was taken before the canvas had finished drawing | canvases are drawn without the graphics card and read back once | by eye |
| Rendering was very slow | taking a picture of the page costs about 90 ms even when it is empty, and opening video inside the browser far more | four moments in each picture, clips unpacked beforehand, putting together while drawing | |
| Dark greys were slightly green | ffmpeg's fast colour conversion rounds red and blue down | `accurate_rnd+full_chroma_int` in `blur.py` | grey 9 must come back as 9, 9, 9 |
| Cheaper blur damaged letters | steps between two moments were guessed from movement | every moment in the blur is really drawn | comparison with 16 real moments |
| `sound` failed on a video without a voice | loudness of silence is not a number, and JSON cannot hold that | the value is left empty | |
| The storyboard would be empty on a Mac | it wrote times with ffmpeg's `drawtext`, which many ffmpeg builds do not have | `board.py` draws it | `setup.sh check` |
| Between a lone part and the next one the bike flashed bright | the dark ended before the next light came | the dark lasts until the next part has its light | |
| A silence cut "four years earlier" in two | two pauses made longer close together: the first moved the sound, and the second was still put at its old place | `voice.py` puts in the last pause first | `voice` fails when a long silence covers a word |
