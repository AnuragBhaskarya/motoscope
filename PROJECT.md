# Motoscope video editor

Makes bike review videos for a YouTube channel. A director agent plans each video and calls helper tools.

**Status:** the finder tools and a first version of the studio (the editor) work. Newest: `videos/bullet-650-value`, the first with the user's own voiceover.
Earlier tests: `videos/bullet-650-test`, and `videos/graph-demo` for the charts.
The user approved the style on 25 December 2026 with `videos/bullet-650-value`. `DIRECTOR.md` is the playbook for planning.

## Goal of the first version

One rough 30-45 second video about one bike, made from start to finish. Then improve the weakest part.

## How a video is made

| Step | Done by | State |
|---|---|---|
| Research and script | director agent | done by hand for the test |
| Edit plan: `plan.json`, every scene | director agent | first version |
| Clips | `tools/clipfinder` | ready |
| Pictures and cutouts | `tools/picfinder` | ready |
| Maps | `tools/mapmaker` | ready |
| Voice | the user, as an mp3. `studio.mjs voice` shortens awkward silences | ready; the tests use a stand-in voice |
| Music and sound effects | `studio/python/sound.py`, placed from the plan | ready; music is a stand-in until the user gives a track |
| Turn the plan into a video | `studio/`, made with Remotion | first version |

## Style

See `STYLE.md`: the reference video, what we copy, what we do better, and the fixed rules. Colours, fonts and sizes are in
`studio/src/theme.ts`. Still to decide: channel name and logo, accent colour, music, and default market and units.

## Edit plan

`videos/<name>/plan.json`. `studio/guide.md` explains it. Times are tied to spoken words, numbers come from `facts.json`, and
clips and pictures are named by their library id, so `get` can fetch the same ones again.

## Where things go

- `tools/` holds code that every video uses.
- `studio/` holds the shared Remotion project: theme, templates and checks. It is installed once, not per video.
- `videos/<name>/` holds everything for one video. `node studio/studio.mjs new <name>` makes its folders, listed in `STYLE.md`.
- Every tool is told which folder to write to. Nothing made for a video is kept inside a tool.

## Decisions

- One bike stays on stage for the whole video. The camera moves; the bike does not dissolve into itself.
- Pictures change while they are moving. A move never stops before a cut, and the video fades in and out.
- The faster something moves, the smaller it must be. Fast frames get motion blur; still text stays sharp.
- The approved video is a yardstick for quality, not a pattern. Core scenes return and adapt; signature scenes stay rare; `plan` refuses repetition.
- The goal is a 15 to 20 minute video of the same quality, planned and drawn chapter by chapter.
- The project works on Linux and on a Mac from the same code. `setup.sh` prepares a new computer and tests it.
- Versions are kept in git, in a public GitHub repository, so nothing private may be committed. It holds no media: clips, pictures, voices and finished videos stay on the computer, and `setup/media.py` fetches clips and pictures again by their ids. `approved-1` is the version the user approved.
- No spoilers: nothing is on screen before the voice names it. `check` tests this.
- No scene is longer than 7.5 s, and a video opens with movement and its first number at once.
- Maps of India use India's own view of its borders. Dots on a map show an amount, and the video says what one dot is.
- Data is shown as smooth charts in our look, with slow dark footage of the bike behind. Only real, sourced values.
- The voiceover is recorded outside and never changed by us, except for the length of its pauses.
- Music needs a written license before `plan` accepts it.
- The bike cutout is at least 1400 px wide and is never enlarged more than 1.4 times. Closer than that, use real footage.
- Show the bike in a colour that is sold in the video's market.
- Every number on screen comes from `facts.json` and has a source.
- Tools find and check. The director agent decides, including when to use general shots of the bike instead of
  the exact part.
- No talking heads, game footage, toys or AI-made pictures.
- Never use a similar bike in place of the right one. Say that nothing was found.
- Clips and pictures belong to others unless a license says otherwise. Keep the source of each one.
