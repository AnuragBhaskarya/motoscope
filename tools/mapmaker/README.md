# mapmaker

Turns public border data into a small map file: one country in detail, its neighbours more simply, and the world very simply.
The studio draws it on a globe, so the same file works from space down to one country.

| File | What it does |
|---|---|
| `maps.py` | reading, simplifying, spreading dots, and the check image |
| `tools.py` | the one definition of the tool; the command line, Python and MCP use it |
| `data/` | border files, not kept in git |

## Border data

Each view of the world's borders is one file, listed in `VIEWS` in `maps.py`. India's:

```bash
curl -L -o tools/mapmaker/data/countries-ind.geojson https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_0_countries_ind.geojson
```

Other views have the same name with another ending, such as `_usa` or `_gbr`. Natural Earth is public domain.

## Test

```bash
.venv/bin/python -m unittest discover tools/mapmaker/tests
```
