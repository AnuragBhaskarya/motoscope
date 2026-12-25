# picfinder

An agent tool that finds real pictures of bikes, parts and other things, and can cut out their backgrounds.
Six tools: `find`, `save`, `reject`, `get`, `library` and `clean`. Everything it needs is in this folder.

## Install

Needs Python 3.11+. From the folder that holds `picfinder/`:

```bash
pip install -e "./picfinder[mcp]"
```

```bash
picfinder doctor
```

```bash
picfinder sites --refresh
```

The last one reads the page lists of the bike websites, which takes a few minutes. It is optional, but without it
the first searches miss some sites. Lists refresh by themselves after two weeks.

The first cutout downloads the withoutBG model once (about 450 MB). After that, cutouts are made on this
computer, with about 1 GB of memory and no graphics card.

## Use

**Command line**, which prints one JSON object:

```bash
picfinder find --bike "Bimota Tesi H2"
picfinder find --bike "KTM 390 Duke" --show exhaust --also "silencer"
picfinder save 3fa9c1:2 --folder path/to/folder               # the whole picture
picfinder save 3fa9c1:2 --folder path/to/folder --no-bg    # a transparent PNG of the subject
picfinder save photo.jpg --folder path/to/folder --no-bg   # also takes files and links
```

**Python**, for your own agent loop:

```python
from picfinder import PicFinder, guide

pics = PicFinder()
tools = pics.schemas("anthropic")           # or "openai"
system_prompt = guide()                     # how an agent should use the tools
result = pics.call(tool_name, tool_input)   # a dict with "ok"; never raises
```

Send the file in `preview_image` or `check_image` to the model yourself.

**MCP**, where the agent gets the instructions and sees the images directly:

```json
{"mcpServers": {"picfinder": {"command": "/path/to/venv/bin/picfinder", "args": ["mcp"]}}}
```

## Sources

| Source | What it gives |
|---|---|
| 10 manufacturers | Royal Enfield, KTM, TVS, Hero, Bajaj, Yamaha, Honda, Triumph, Ducati and Bimota. Only the bike's own maker is asked |
| 4 bike sites | Motorcycle News, Cycle World, Bennetts and BikeWale |
| Pinterest | Fills the gaps. Rights are usually unclear, so `page` is saved to check |
| Openverse | Flickr and Wikimedia photos that may be edited and used commercially. `--source open` uses only this |
| `--page LINK` | Pictures from one web page, such as the manufacturer's page for the bike |

To add a website, copy a block in `sites.toml`. `--source sites` uses only these websites. Their `robots.txt` rules are
followed. Bikes Republic was left out because it asks for 30 seconds between requests.

Bing and DuckDuckGo were tried and left out: they block automated searches.

## How it works

1. `find` opens the page about the bike on each website, found in saved page lists, and searches Pinterest and Openverse
   at the same time. Websites get 12 seconds. It leaves out pictures Pinterest codes as AI-made or edited, and those whose text says
   they are drawings, toys, clothes or from watermarked stock sites.
2. It drops pictures described as another bike or model number, ranks the rest with the manufacturer's first, removes copies, and shows small
   versions in one grid. Full pictures are not downloaded yet.
3. `save` downloads one full picture. With `no_bg` it cuts out the subject, looks again more closely if the subject
   is small, removes loose specks, cleans the edges and trims the result.
4. `get` makes a saved picture again from its source, and says so if the source is gone or has changed.

| File | Job |
|---|---|
| `tools.py` | The one definition of every tool and option |
| `finder.py` | What each tool does |
| `sites.toml`, `sites.py` | The bike websites, and choosing the right pages on them |
| `sources.py` | Pinterest, Openverse and reading web pages |
| `ranking.py` | Bike matching, fakes and order |
| `cutout.py`, `images.py` | Background removal, and grids and comparisons |
| `library.py`, `settings.py` | The record of saved pictures, and the folders |
| `cli.py`, `mcp_server.py`, `guide.md` | Command line, MCP server and agent instructions |

Pictures go to the `folder` given to `save` and `get`. There is no default, so the caller always decides. `clean` deletes
only the pictures made by this tool in the folder it is given.

The tool's own records and model are kept in `picfinder/data/`, set by `picfinder.toml`. `--home`, `PicFinder(home=...)` or `PICFINDER_HOME`
change that. Back up `library.db`. `cache/` is safe to delete, but old picks stop working.

Offline tests: `python -m unittest discover picfinder/tests`

## Limits

- It matches bikes by their text, not by sight. Someone has to look at the images.
- Some AI-made pictures are not marked as such and get through.
- Pinterest search is not an official service, so it can change or stop working.
- Websites change. If one stops giving pictures, `picfinder sites` shows its page list, and `failed_sources` the reason.
- Pictures without a `license` belong to someone, manufacturers included. Check the rights before publishing.
