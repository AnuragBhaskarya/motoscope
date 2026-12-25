"""The clip library: a SQLite record of where each clip came from, so it can be downloaded again.

It never answers a search for footage."""
import hashlib
import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
create table if not exists clips (
    id text primary key,
    source text not null,           -- page link or local file to get it from again
    video text not null,
    start real not null,
    end real not null,
    bike text,
    shows text not null,
    kind text not null default 'part',      -- part or broll
    status text not null default 'new',     -- new, approved, rejected or gone
    title text, channel text, license text, note text,
    width integer, height integer, fit text, fps integer,
    fingerprint text,               -- to confirm a re-download is the same shot
    file text,                      -- the latest copy, which may have been moved or deleted
    added real, confirmed real      -- when the source was last known to work
);
create table if not exists uses (clip text, project text, at real, primary key (clip, project));
create index if not exists clips_status on clips (status, bike);
"""


def make_id(source, start, end):
    return "c" + hashlib.sha1(f"{source}|{start:.1f}|{end:.1f}".encode()).hexdigest()[:8]


def fingerprint_distance(a, b):
    """Average number of differing bits out of 64 per frame. The same shot scores close to 0."""
    a, b = json.loads(a), json.loads(b)
    return sum(bin(int(x, 16) ^ int(y, 16)).count("1") for x, y in zip(a, b)) / max(1, min(len(a), len(b)))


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

    def add(self, clip, project=None):
        """Save a clip and return its id. Cutting the same clip again keeps its status."""
        clip = {**clip, "id": make_id(clip["source"], clip["start"], clip["end"]),
                "added": time.time(), "confirmed": time.time()}
        names = list(clip)
        update = ",".join(f"{n}=excluded.{n}" for n in names if n not in ("id", "added"))
        with self.db() as conn:
            conn.execute(f"insert into clips ({','.join(names)}) values ({','.join('?' * len(names))}) "
                         f"on conflict (id) do update set {update}", list(clip.values()))
        if project:
            self.record_use(clip["id"], project)
        return clip["id"]

    def record_use(self, clip, project):
        with self.db() as conn:
            conn.execute("insert or ignore into uses values (?,?,?)", (clip, project, time.time()))

    def find_one(self, key):
        """Look a clip up by its id or its local file."""
        with self.db() as conn:
            row = conn.execute("select * from clips where id = ? or file = ? order by added desc",
                               (key, str(Path(key).expanduser().resolve()))).fetchone()
        return dict(row) if row else None

    def change(self, clip, **values):
        with self.db() as conn:
            conn.execute(f"update clips set {','.join(f'{k}=?' for k in values)} where id = ?",
                         [*values.values(), clip])

    def mark(self, keys, status):
        done, unknown = [], []
        for key in keys:
            clip = self.find_one(key) if key else None
            if clip:
                self.change(clip["id"], status=status)
                done.append(clip["id"])
            else:
                unknown.append(key)
        return done, unknown

    def approved(self, matches):
        """Approved clips that match, least used first."""
        with self.db() as conn:
            rows = conn.execute(
                "select c.*, (select count(*) from uses u where u.clip = c.id) as times_used from clips c "
                "where status = 'approved' order by times_used, added").fetchall()
        return [c for c in map(dict, rows) if matches(c)]

    def used_up(self, project=None):
        """Moments not to offer: rejected ones, and those already cut for this project."""
        with self.db() as conn:
            return [tuple(r) for r in conn.execute(
                "select video, start, end from clips where status = 'rejected' "
                "or id in (select clip from uses where project = ?)", (project or "",))]

    def with_files(self):
        with self.db() as conn:
            return [dict(r) for r in conn.execute(
                "select * from clips where file is not null and status != 'new'")]
