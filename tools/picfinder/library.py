"""A SQLite record of every saved picture, so it can be made again from its source."""
import hashlib
import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
create table if not exists pics (
    id text primary key,
    item text not null,             -- the picture's source, links, title and license, as JSON
    item_id text not null,
    bike text, shows text,
    no_bg integer not null,
    width integer, height integer, max_size integer,
    fingerprint text,               -- of the original, to confirm a new download is the same picture
    status text not null default 'saved',   -- saved, rejected or gone
    file text,
    added real
);
"""


class Library:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def db(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path, timeout=30)  # waits if another agent is writing
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                conn.executescript(SCHEMA)
                yield conn
        finally:
            conn.close()

    @staticmethod
    def make_id(item, no_bg):
        return "i" + hashlib.sha1(f"{item['url']}|{bool(no_bg)}".encode()).hexdigest()[:8]

    def add(self, item, **values):
        row = {"id": self.make_id(item, values["no_bg"]), "item": json.dumps(item, ensure_ascii=False),
               "item_id": item["id"], "status": "saved", "added": time.time(), **values}
        with self.db() as conn:
            conn.execute(f"insert or replace into pics ({','.join(row)}) values ({','.join('?' * len(row))})",
                         list(row.values()))
        return row["id"]

    def rows(self, where="1", *values):
        with self.db() as conn:
            found = conn.execute(f"select * from pics where {where} order by added desc", values).fetchall()
        return [{**dict(r), "item": json.loads(r["item"])} for r in found]

    def one(self, key):
        return next(iter(self.rows("id = ? or file = ?", key, str(Path(key).expanduser().resolve()))), None)

    def change(self, key, **values):
        with self.db() as conn:
            conn.execute(f"update pics set {','.join(f'{k}=?' for k in values)} where id = ?", [*values.values(), key])

    def rejected(self):
        """Ids and fingerprints, because the same picture is often pinned many times."""
        rows = self.rows("status = 'rejected'")
        return {r["item_id"] for r in rows}, [r["fingerprint"] for r in rows if r["fingerprint"]]
