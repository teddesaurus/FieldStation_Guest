"""Validated SQLite backup/restore to a new path; never replaces a world.

Stop all workers before restoring or switching databases. Imported books and
other local files require a separate full-directory backup.
"""
import argparse
import datetime
import json
import os
import sqlite3
import tempfile
import storage
from contextlib import closing
from pathlib import Path


def validate(db):
    if db.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]:
        raise ValueError('SQLite integrity check failed')
    row=db.execute('SELECT tick,state FROM snapshots ORDER BY tick DESC LIMIT 1').fetchone()
    if row is None:raise ValueError('No world snapshot')
    state=json.loads(row[1])
    if not isinstance(state,dict) or type(state.get('tick'))!=int or state['tick']!=row[0] or not {'day','minute','air_c','rain_mm'}<=state.keys():
        raise ValueError('Invalid latest world snapshot')
    storage.verify(db)
    return state['tick']


def copy_world(source,destination,*,compact=False):
    source=Path(source).resolve();destination=Path(destination).absolute()
    if not source.is_file() or source==destination.resolve():
        raise ValueError('Select an existing source and distinct destination')
    if any(os.path.lexists(str(destination)+suffix) for suffix in ('','-wal','-shm','-journal')):
        raise FileExistsError('Destination or SQLite sidecar already exists')
    destination.parent.mkdir(parents=True,exist_ok=True)
    fd,staging=tempfile.mkstemp(prefix='.fieldstation-copy-',suffix='.sqlite3',dir=destination.parent)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True,timeout=15)) as src, closing(sqlite3.connect(staging,timeout=15)) as dst:
            src.backup(dst)
            validate(dst)
            if compact:
                dst.execute('VACUUM')
                validate(dst)
        # Atomic no-overwrite publication on a hardlink-capable filesystem.
        # A crash before this operation cannot leave a misleading target file.
        os.link(staging,destination)
    finally:
        for suffix in ('','-wal','-shm','-journal'):
            Path(staging+suffix).unlink(missing_ok=True)
    return destination


def backup(source,destination):return copy_world(source,destination)
def restore(source,destination):return copy_world(source,destination)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('--destination',type=Path)
    p.add_argument('--restore',action='store_true',help='Validate and copy a backup into a NEW world path')
    a=p.parse_args()
    if a.restore and a.destination is None:p.error('Restore requires an explicit new destination')
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out=a.destination or a.source.parent/'backups'/f'{a.source.stem}-{stamp}.sqlite3'
    print((restore if a.restore else backup)(a.source,out))

if __name__=='__main__':main()
