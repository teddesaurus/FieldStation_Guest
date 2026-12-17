"""Lossless snapshot archive. No history is dropped or reconstructed.

The current snapshot and recent ticks remain ordinary SQLite text. Older
snapshots are compressed independently, with byte count and digest. All
operations on a live database are transactional; compacting creates a new copy.
"""
import argparse
import hashlib
import json
import sqlite3
import zlib
from contextlib import closing
from pathlib import Path

KEEP_TICKS = 2 * 96
BATCH = 96
INTERVAL = 24
MAX_BYTES = 32 * 1024 * 1024


def exists(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='snapshot_archive'").fetchone())


def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS snapshot_archive (tick INTEGER PRIMARY KEY, payload BLOB NOT NULL, raw_bytes INTEGER NOT NULL, sha256 TEXT NOT NULL)')


def checked_text(tick, raw):
    try:
        state = json.loads(raw)
        if not isinstance(state, dict) or type(state.get('tick')) is not int or state['tick'] != tick:
            raise ValueError('Tick mismatch')
        return state
    except (ValueError, TypeError) as exc:
        raise ValueError(f'Invalid snapshot at tick {tick}') from exc


def decode(tick, payload, size, digest):
    try:
        if type(size) is not int or not 0 < size <= MAX_BYTES:
            raise ValueError('Invalid length')
        d = zlib.decompressobj()
        raw = d.decompress(payload, size + 1)
        if len(raw) != size or not d.eof or d.unused_data or d.unconsumed_tail:
            raise ValueError('Invalid compressed data')
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError('Digest mismatch')
        text = raw.decode('utf-8')
        checked_text(tick, text)
        return text
    except (zlib.error, ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f'Archive verification failed at tick {tick}') from exc


def archive_batch(db, keep=KEEP_TICKS, limit=BATCH):
    """Caller owns a write transaction. Any failure must roll it back."""
    if not db.in_transaction:
        raise ValueError('Archive requires a write transaction')
    if type(keep) is not int or keep < 1 or type(limit) is not int or not 1 <= limit <= 1024:
        raise ValueError('Invalid archive limits')
    setup(db)
    latest = db.execute('SELECT MAX(tick) FROM snapshots').fetchone()[0]
    if latest is None:
        raise ValueError('No current snapshot')
    rows = db.execute('SELECT tick,state FROM snapshots WHERE tick<=? ORDER BY tick LIMIT ?', (latest-keep,limit)).fetchall()
    for tick, text in rows:
        checked_text(tick,text)
        raw = text.encode('utf-8')
        if not 0 < len(raw) <= MAX_BYTES:
            raise ValueError(f'Snapshot too large to archive at tick {tick}')
        packed = zlib.compress(raw,6)
        digest = hashlib.sha256(raw).hexdigest()
        db.execute('INSERT INTO snapshot_archive VALUES (?,?,?,?)',(tick,packed,len(raw),digest))
        if decode(tick,packed,len(raw),digest) != text:
            raise ValueError('Archive round trip mismatch')
        db.execute('DELETE FROM snapshots WHERE tick=?',(tick,))
    return len(rows)


def _ticks(db, clause='', params=(), suffix=''):
    sql = 'SELECT tick FROM snapshots' + clause
    args = tuple(params)
    if exists(db):
        sql += ' UNION ALL SELECT tick FROM snapshot_archive' + clause
        args += tuple(params)
    return [r[0] for r in db.execute(sql+suffix,args)]


def texts(db, ticks):
    """Read only the requested snapshots, with corruption/overlap detection."""
    if len(set(ticks)) != len(ticks):
        raise ValueError('Duplicate snapshot tick')
    for tick in ticks:
        hot = db.execute('SELECT state FROM snapshots WHERE tick=?',(tick,)).fetchone()
        cold = db.execute('SELECT payload,raw_bytes,sha256 FROM snapshot_archive WHERE tick=?',(tick,)).fetchone() if exists(db) else None
        if hot and cold:
            raise ValueError(f'Overlapping snapshot at tick {tick}')
        if hot:
            yield tick,hot[0]
        elif cold:
            yield tick,decode(tick,*cold)


def selected(db,ticks):
    return texts(db,sorted(set(ticks)))


def history(db,limit):
    ticks = _ticks(db,suffix=' ORDER BY tick DESC LIMIT '+str(limit))
    return [checked_text(tick,text) for tick,text in texts(db,list(reversed(ticks)))]


def verify(db):
    """Full cold checksum audit plus hot JSON/tick checks. No mutation."""
    hot_count=0
    latest=None
    for tick,raw in db.execute('SELECT tick,state FROM snapshots ORDER BY tick'):
        checked_text(tick,raw)
        latest=tick
        hot_count+=1
    if latest is None:
        raise ValueError('No current snapshot')
    cold_count=raw_bytes=packed_bytes=0
    if exists(db):
        if db.execute('SELECT 1 FROM snapshots JOIN snapshot_archive USING(tick) LIMIT 1').fetchone():
            raise ValueError('Overlapping hot and archived ticks')
        for tick,payload,size,digest in db.execute('SELECT * FROM snapshot_archive ORDER BY tick'):
            if tick>=latest:
                raise ValueError('Archive contains current or future tick')
            decode(tick,payload,size,digest)
            cold_count+=1; raw_bytes+=size; packed_bytes+=len(payload)
    return dict(latest_tick=latest,hot=hot_count,archived=cold_count,
                archived_raw_bytes=raw_bytes,archived_compressed_bytes=packed_bytes)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('database',type=Path)
    p.add_argument('--archive',action='store_true',help='Move old snapshots in bounded write transactions')
    p.add_argument('--compact-copy',type=Path,help='Create a verified, compact NEW database; never replace source')
    a=p.parse_args()
    if not a.database.is_file():p.error('Existing world database required')
    if a.archive:
        with closing(sqlite3.connect(a.database,timeout=15)) as db:
            while True:
                with db:
                    db.execute('BEGIN IMMEDIATE')
                    n=archive_batch(db)
                if n<BATCH:break
    with closing(sqlite3.connect(a.database.resolve().as_uri()+'?mode=ro',uri=True,timeout=15)) as db:
        db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
        print(json.dumps(verify(db),indent=2))
    if a.compact_copy:
        from backup import copy_world
        print(copy_world(a.database,a.compact_copy,compact=True))


if __name__=='__main__':main()
