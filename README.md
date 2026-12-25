# Motoscope

Tools for making bike review videos. The plan and its progress are in `PROJECT.md`.

| Folder | What it holds |
|---|---|
| `tools/clipfinder/` | Finds and cuts short clips from YouTube |
| `tools/picfinder/` | Finds pictures of bikes and parts, and removes backgrounds |
| `tools/mapmaker/` | Makes maps of a country for the studio |
| `studio/` | Turns a video's plan into the video, with Remotion. Its `guide.md` says how |
| `videos/` | One folder for each video |
| `DIRECTOR.md` | How to plan a video. For the agent that directs it |

## Set up

Needs Python 3.11+, `ffmpeg` and `node`. From this folder:

```bash
python -m venv .venv
.venv/bin/pip install -e "./tools/clipfinder[mcp]" -e "./tools/picfinder[mcp]" -e "./tools/mapmaker[mcp]"
.venv/bin/clipfinder doctor
.venv/bin/picfinder doctor
.venv/bin/mapmaker doctor
```

mapmaker needs one border file. `tools/mapmaker/README.md` has the command.

The studio also needs its packages once:

```bash
npm --prefix studio install
```

And its speech tools once, in their own environment. `voice` uses them. The stand-in voice also needs `en_US-ryan-high.onnx` and its `.json`
from the Piper voices page in `studio/models/`.

```bash
python -m venv studio/.speech
studio/.speech/bin/pip install faster-whisper piper-tts
studio/.speech/bin/python -c "from faster_whisper import WhisperModel as W; [W(m, download_root='studio/models/hf/hub') for m in ('small.en', 'base.en')]"
```

Remotion is free for individuals and companies of up to 3 people. Larger companies need a paid license.

## Test

```bash
.venv/bin/python -m unittest discover tools/clipfinder/tests
.venv/bin/python -m unittest discover tools/picfinder/tests
.venv/bin/python -m unittest discover tools/mapmaker/tests
```

After changing the studio, check that the approved look is the same:

```bash
node studio/studio.mjs approved bullet-650-value
```

## Adding a tool

Give it one folder in `tools/` that works on its own, laid out like the others:

- `pyproject.toml`, and `<name>.toml` for settings. No fixed paths in the code.
- `tools.py` defines each tool once. The command line, Python and MCP all use it.
- Every call returns JSON with `ok`, and an `error` that says what to do next.
- `guide.md` is for the agent that uses it, `README.md` for whoever changes it.
- The caller says where results go, with a required `folder`. `data/` holds only the tool's own records and cache.
- `tests/` runs offline.
