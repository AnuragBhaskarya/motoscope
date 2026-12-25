# Motoscope

Tools for making bike review videos. The plan and its progress are in `PROJECT.md`.

> **Agent: were you asked to set this up?** Read `SETUP.md` and follow it to the end. It is made so that the link and "set it up for me" are enough.

| Folder | What it holds |
|---|---|
| `tools/clipfinder/` | Finds and cuts short clips from YouTube |
| `tools/picfinder/` | Finds pictures of bikes and parts, and removes backgrounds |
| `tools/mapmaker/` | Makes maps of a country for the studio |
| `studio/` | Turns a video's plan into the video, with Remotion. Its `guide.md` says how |
| `videos/` | One folder for each video |
| `setup.sh`, `setup/` | Sets up and tests a new computer |
| `DIRECTOR.md` | How to plan a video. For the agent that directs it |

## Set up

```bash
./setup.sh
```

It installs everything, tunes itself to the computer and tests it. `SETUP.md` explains it. It works on macOS 15 or newer and on Linux.

Remotion is free for individuals and companies of up to 3 people. Larger companies need a paid license.

## Test

```bash
./setup.sh check
```

`./setup.sh check quick` takes about a minute: the tools, their tests, every plan, and whether the approved look is unchanged. Run it after changing the studio.

## Adding a tool

Give it one folder in `tools/` that works on its own, laid out like the others:

- `pyproject.toml`, and `<name>.toml` for settings. No fixed paths in the code.
- `tools.py` defines each tool once. The command line, Python and MCP all use it.
- Every call returns JSON with `ok`, and an `error` that says what to do next.
- `guide.md` is for the agent that uses it, `README.md` for whoever changes it.
- The caller says where results go, with a required `folder`. `data/` holds only the tool's own records and cache.
- `tests/` runs offline.
