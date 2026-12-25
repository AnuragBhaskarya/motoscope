# clipfinder

An agent tool that finds, checks and cuts short video clips with no talking heads, and can download
saved ones again. It is one Python package with ten tools: `find`, `cut`, `approve`, `reject`, `get`, `library`,
`clean`, `preview`, `read` and `search`.

Everything it needs is in this folder: code, settings, tests and data. To use it in another project,
copy the folder there.

## Install

Needs Python 3.11+, `ffmpeg` and `node`. From the folder that holds `clipfinder/`:

```bash
pip install -e "./clipfinder[mcp]"
```

```bash
clipfinder doctor
```

`doctor` checks that everything works and shows which folders are in use. Leave out `[mcp]` if you do not
need the MCP server.

## Connect an agent

All three ways offer the same tools with the same options and results.

**MCP**, for Claude and other MCP clients. The agent gets the instructions and sees the images directly:

```json
{"mcpServers": {"clipfinder": {"command": "/path/to/venv/bin/clipfinder",
                               "args": ["mcp"]}}}
```

**Python**, for your own agent loop:

```python
from clipfinder import ClipFinder, guide

clips = ClipFinder()
tools = clips.schemas("anthropic")        # or "openai"
system_prompt = guide()                   # how an agent should use the tools
result = clips.call(tool_name, tool_input)  # a dict with "ok"; never raises
```

With this route, send the file in `preview_image` or `check_image` to the model yourself.
For direct use, every tool is a method that raises `ClipError`: `clips.find(bike="...", show="...")`.

**Command line**, which prints one JSON object:

```bash
clipfinder find --bike "Bimota Tesi H2" --show "hub center steering" --also "front swingarm"
clipfinder find --bike "Ducati Panigale V4" --broll cornering
clipfinder cut 3fa9c1:2 --folder path/to/folder --project tesi-review
clipfinder approve c1a2b3c4d
clipfinder get c1a2b3c4d --folder path/to/folder --size 1080x1920 --fit crop
```

`clipfinder guide` prints the agent instructions, and `clipfinder find --help` lists every option.

## Where files go

Clips go to the `folder` given to `cut` and `get`. There is no default, so the caller always decides. `clean` deletes only
the clips made by this tool in the folder it is given.

The tool's own records are kept in `clipfinder/data/`, set by the `clipfinder.toml` in this folder. The home folder is the first
of these that is set:

1. `--home` or `ClipFinder(home=...)`
2. the `CLIPFINDER_HOME` variable
3. a `clipfinder.toml` in the current folder or one above it
4. the `clipfinder.toml` in this folder
5. the user data folder, `~/.local/share/clipfinder` on Linux

| In the home folder | What it is |
|---|---|
| `library.db` | SQLite record of every clip: source, times, bike, subject, fingerprint. **Back this up** |
| `cache/` | Searches, captions and preview images. Safe to delete, but old picks stop working |

`clipfinder.toml` can also set `cache`, `database`, `size` and `fps`.

## How it works

1. `find` searches YouTube, drops videos about other bikes, games and toys (by title), and
   looks in captions and chapters for the requested words. With `broll` it ignores captions and picks sharp, varied, well-lit frames.
2. Frames near those moments that show a face or are blank are removed, then the rest are checked in HD.
3. `cut` downloads only a few seconds, trims to one continuous shot, and checks 8 frames for faces.
4. `get` downloads a saved clip again and compares its fingerprint. If the source is gone, it says so and
   gives the input for a new search. It never sends a different clip.

The library is only a record for `get`. `find` never answers from it, so every request is a fresh search.

## When nothing fits

The tool reports, and the agent decides, because only the agent knows the script. If a search about a bike is not
`strong`, the result includes `fallback`: the input for a general B-roll search of the same bike. The
agent uses it if the line still makes sense, or reports that there is no clip. See `clipfinder guide`.

| File | Job |
|---|---|
| `tools.py` | The one definition of every tool and option. Add or change tools here |
| `finder.py` | What each tool does |
| `sources.py` | Search, video details and captions |
| `ranking.py`, `bikes.py` | Matching words and bike names |
| `frames.py`, `guards.py` | Preview frames, and the face, blank and movement checks |
| `cutting.py` | Downloading and encoding |
| `library.py`, `settings.py` | The database, and the folders |
| `cli.py`, `mcp_server.py`, `guide.md` | Command line, MCP server and agent instructions |

Offline tests: `python -m unittest discover clipfinder/tests`

## Limits

- Ratings are about what was said, not what is visible. Someone has to look at the images.
- Not detected: logos, on-screen text, people from behind, and the exact model year.
- Clips have no sound.
- Run at most two tools at once. YouTube slows down or refuses more. The MCP server enforces this.
- If YouTube stops working, update first: `pip install -U "yt-dlp[default]"`
- `mtcnn-opencv`, the face detector, does not state a license on PyPI. Check that before selling this tool.
- Clips belong to their creators. Check the rights before publishing.
