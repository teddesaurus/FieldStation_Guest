"""FieldStation guest edition: a virgin, disposable ecological world.

No operator server, existing world, inhabitant, inference provider or network
service beyond a loopback HTTP observer. The clock is the only writer.
"""
import argparse
import math
import sqlite3
import tempfile
import threading
import sys
import webbrowser
from contextlib import contextmanager
from http.server import HTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

import interior
import library
import workshop
import resident
from world import World
from visitor import VisitorHandler, ROOT
from art_assets import LANDSCAPE_PATHS, CLOSE_PATHS, CLOSE_PAGES
from naturalist import PLATE_PATHS

# Never forward arbitrary routes to the operator or filesystem.
PUBLIC_PAGES = frozenset(('/observatory','/world','/explore','/naturalist','/close'))
PUBLIC_ASSETS = frozenset(('/terrain-art.js','/landscape-art.js','/world-view.js','/geography.js',
    '/shared-observatory.js','/resident-status.js','/explore.js','/fieldstation.css',
    '/naturalist.js','/naturalist.css','/close-art.js','/close.js','/close.css','/bear-sprite.png'))
PUBLIC_API = frozenset(('/api/map','/api/map/markers','/api/explore','/api/naturalist','/api/now',
    '/api/observe','/api/route','/api/ecology','/api/shared-inventory','/api/close','/api/resident/public'))
GUEST_PAGES = {'/':('guest.html','text/html'),'/guest.css':('guest.css','text/css'),
    '/guest.js':('guest.js','text/javascript'),'/interior':('interior.html','text/html'),
    '/interior.js':('interior.js','text/javascript'),'/embodiment.js':('embodiment.js','text/javascript'),
    '/workshop':('workshop.html','text/html'),'/workshop.js':('workshop.js','text/javascript'),
    '/library':('library.html','text/html'),'/library-view.js':('library-view.js','text/javascript')}
GUEST_ART = {f'/guest-art/{k}.webp' for k in ('landscape','cottage','pond-close','workshop','notebook')}
# Exact assets actually consumed by interior.js. Bear artwork is a design asset,
# not an active inhabitant; the renderer receives actor:null in guest mode.
INTERIOR_ART = {f'/interior-art/{k}.webp' for k in (
    'illustrated-architecture','window','attic-painted','painted-read','painted-sleep','painted-cook',
    'painted-eat','painted-write','seated','illustrated-hearth','illustrated-chair','illustrated-bed',
    'illustrated-shelf','illustrated-table','home-lamp','illustrated-desk','illustrated-dining',
    'illustrated-woodchair','illustrated-stove','illustrated-sink','illustrated-cupboard',
    'illustrated-counter','illustrated-chest','illustrated-fridge','illustrated-freezer',
    'illustrated-bench','workshop-painted')} | {'/interior-art/bear.png'}
BUILTIN_BOOKS = frozenset(library.BOOKS) | frozenset(library.POEMS)

# An intentionally brief label on every page. No fabricated guest identity.
def guest_page(file):
    s=(ROOT/file).read_text(encoding='utf-8')
    if file=='guest.html':return s.encode()
    s=s.replace('href="/">Observatory</a>','href="/">Guest entrance</a>')
    s=s.replace('href="/">FieldStation</a>','href="/">Guest entrance</a>')
    s=s.replace(' · <a href="/letters">Shared letters</a>','').replace('<a href="/letters">Shared letters</a>','')
    s=s.replace(' · <a href="/correspondence">Correspondence (rehearsal)</a>',' · <a href="/interior">Cottage</a> · <a href="/world">Landscape</a>')
    s=s.replace('<a href="/domestic">Arrange home</a>','<a href="/library">Library</a>')
    s=s.replace('<option value="auto">Follow activity</option>','<option value="auto">Living space (overview)</option>')
    s=s.replace('<label><input id="unstocked" type="checkbox"> Include titles not yet supplied</label>','<input id="unstocked" type="checkbox" hidden disabled>')
    s=s.replace('Personal reading positions, annotations, research and the commonplace book belong to the resident and are not displayed here.','These are the original, bundled starter texts. No personal books or records are included.')
    s=s.replace('Your camera is independent of the inhabitant.','You are moving only the observation point; the world is uninhabited.')
    s=s.replace('FIELDSTATION / 015.3 · OBSERVATORY','FIELDSTATION / GUEST OBSERVATORY')
    s=s.replace('<!-- LOCAL_NAV -->','· <a href="/">Guest entrance</a> · <a href="/interior">Cottage</a> · <a href="/workshop">Workshop</a> · <a href="/library">Library</a>')
    s=s.replace('FIELDSTATION / THE WORLD','FIELDSTATION / GUEST EDITION · UNOCCUPIED')
    s=s.replace('FIELDSTATION / 017 · LOCAL WORKSHOP LEDGER','FIELDSTATION / EMPTY WORKROOM')
    s=s.replace('The resident chooses whether to use it.','No inhabitant is present; no projects have been assigned.')
    return s.encode()

class GuestHandler(VisitorHandler):
    # This handler receives only a freshly initialized temporary database.
    # Request paths cannot select a database, file path, actor or action.
    def setup(self):
        self.request.settimeout(8)
        super().setup()
    def local_host(self):
        return self.headers.get('Host','')==f'127.0.0.1:{self.server.server_port}'
    def page(self,file):
        return guest_page(file)
    def source_snapshot(self):
        s=self.server.world.latest()
        return s,{'active':False,'tick':s['tick']}
    def markers(self):return []
    def letters(self):return []
    def log_message(self,format,*args):
        # A visitor's browsing path is not retained as a log.
        pass
    def read(self,head=False):
        if not self.local_host():
            return self.reply({'error':'Use the printed loopback address'},status=403,head=head)
        try:
            if len(self.path)>4096:raise ValueError('Request too long')
            u=urlsplit(self.path);p=u.path;q=parse_qs(u.query,max_num_fields=32)
            if p in GUEST_PAGES:
                f,t=GUEST_PAGES[p];data=self.page(f) if t=='text/html' else (ROOT/f).read_bytes()
                return self.reply(data,t+'; charset=utf-8',head=head)
            if p in GUEST_ART | INTERIOR_ART:
                f=ROOT/p[1:]
                if not f.is_file():return self.reply({'error':'Asset unavailable'},status=404,head=head)
                return self.reply(f.read_bytes(),'image/png' if p.endswith('.png') else 'image/webp',head=head)
            if p=='/api/visit':
                s=self.server.world.latest()
                return self.reply({'mode':'uninhabited guest edition','resident_present':False,'tick':s['tick'],'day':s['day'],'minute':s['minute'],
                    'season':s['biosphere']['season'],'clock':'frozen' if self.server.interval is None else 'running',
                    'interval_seconds':self.server.interval,'clock_error':self.server.clock_error,'read_only':True,'disposable':True,
                    'views':{'entrance':'/','landscape':'/world','map':'/explore','close':'/close','cottage':'/interior','workshop':'/workshop','notebook':'/naturalist','books':'/library','observatory':'/observatory'},
                    'observations':{'clock_and_landscape':'/api/now','ecology':'/api/ecology','map':'/api/map',
                        'site':'/api/observe?site=woodland:edge','route':'/api/route?start=home:cottage&end=pond:shore','coordinates':'/api/explore?x=220&y=390',
                        'close':'/api/close?site=pond:shore','cottage':'/api/interior','workshop':'/api/workshop',
                        'notebook':'/api/naturalist','oak':'/api/naturalist?species=oak','books':'/api/library/search','text':'/api/library/page?id=fieldcraft'}},head=head)
            if p=='/api/interior':
                # No use of operator interior.project(), imported personal books or actor state.
                s=self.server.world.latest()
                return self.reply(interior.project_state(s,None,library_count=len(BUILTIN_BOOKS)),head=head)
            if p=='/api/workshop':
                return self.reply(workshop.view(self.server.world.latest()),head=head)
            if p=='/api/library/search':
                return self.reply(library.search(q.get('query',[''])[0],int(q.get('offset',['0'])[0]),12,False,include_imported=False),head=head)
            if p=='/api/library/page':
                book=q.get('id',[''])[0]
                if book not in BUILTIN_BOOKS:return self.reply({'error':'Only bundled starter texts are included'},status=400,head=head)
                return self.reply(library.section(book,int(q.get('chapter',['0'])[0]),int(q.get('offset',['0'])[0])),head=head)
            if p in PUBLIC_PAGES | PUBLIC_ASSETS | PUBLIC_API | LANDSCAPE_PATHS | CLOSE_PATHS | PLATE_PATHS | {'/favicon.ico'}:
                return super().read(head)
            return self.reply({'error':'Not part of the guest edition'},status=404,head=head)
        except (ValueError,TypeError,OverflowError,KeyError,IndexError):
            return self.reply({'error':'Invalid guest request'},status=400,head=head)
        except (OSError,sqlite3.Error):
            return self.reply({'error':'Guest view unavailable'},status=503,head=head)
    def deny(self):
        self.reply({'error':'Guest edition is read-only'},status=405)
    do_POST=do_PUT=do_PATCH=do_DELETE=do_OPTIONS=do_CONNECT=do_TRACE=deny

class GuestServer(HTTPServer):
    allow_reuse_address=True
    def __init__(self,world,port,interval):
        self.world=world;self.database=world.path;self.interval=interval;self.clock_error=False
        super().__init__(('127.0.0.1',port),GuestHandler)

@contextmanager
def visit(port=8003,interval=30,start_ticks=24):
    """Create a fresh starter world. No path arg and no call to activation.
    Close the clock/server before deleting the temporary world on exit.
    """
    if type(port)!=int or (port!=0 and not 1024<=port<=65535) or port in (8000,8001):raise ValueError('Choose a guest port (8003 or 0 for a free port)')
    if interval is not None and (type(interval) not in (int,float) or not math.isfinite(interval) or not 1<=interval<=3600):raise ValueError('Interval must be 1–3600 seconds')
    if type(start_ticks)!=int or not 0<=start_ticks<=96:raise ValueError('Invalid starter time')
    with tempfile.TemporaryDirectory(prefix='fieldstation-guest-') as tmp:
        world=World(Path(tmp)/'guest.sqlite3')
        for _ in range(start_ticks):world.step()
        # Assert no initialized actor before starting the observer.
        with world.connect() as db:
            if resident.load(db) is not None:raise RuntimeError('Guest world must be uninhabited')
        with GuestServer(world,port,interval) as server:
            stop=threading.Event()
            def clock():
                while not stop.wait(interval):
                    try:world.step()
                    except Exception:
                        server.clock_error=True
                        print('Guest clock stopped: simulation tick failed.',file=sys.stderr,flush=True)
                        break
            thread=threading.Thread(target=clock,name='guest-ecology-clock',daemon=True) if interval is not None else None
            if thread:thread.start()
            try:yield server
            finally:
                stop.set()
                if thread:thread.join()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8003,help='Loopback port; 0 requests a free port')
    parser.add_argument('--interval',type=float,default=30,help='Real seconds per 15 simulated minutes')
    parser.add_argument('--frozen',action='store_true',help='Hold the initial noon view still')
    parser.add_argument('--no-browser',action='store_true',help='Print URL only (for headless visitors)')
    a=parser.parse_args()
    if sys.version_info<(3,10):parser.error('FieldStation requires Python 3.10 or newer')
    try:
        with visit(a.port,None if a.frozen else a.interval) as server:
            url=f'http://127.0.0.1:{server.server_port}/'
            print('Welcome to FieldStation — uninhabited guest edition',flush=True)
            print(f'Open {url} in a browser. No account, keys, model, or original world needed.',flush=True)
            print('Close with Ctrl+C. This disposable world is removed on normal exit.',flush=True)
            if not a.no_browser:
                try:webbrowser.open(url,new=1)
                except Exception:pass
            try:server.serve_forever(poll_interval=.25)
            except KeyboardInterrupt:pass
    except (ValueError,OSError) as e:parser.error(str(e))

if __name__=='__main__':main()
