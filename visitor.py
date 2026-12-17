"""Read-only public landscape service, distinct from the operator server.
Bind to loopback; publish only this port through a separately configured HTTPS proxy.
"""
import argparse
import json
import sqlite3
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit, parse_qs
from collections import Counter
from geography import SITES, observe
from world import DEFAULT_DB, migrate
from resident import load, project
from shared_observatory import MAP, ecology, inventory, route
from naturalist import notebook, PLATE_PATHS
from art_assets import LANDSCAPE_PATHS, CLOSE_PATHS, CLOSE_PAGES
import microhabitat

ROOT = Path(__file__).parent
VIEWS = frozenset(('meadow:dry_rise','woodland:edge','pond:shore','wetland:edge',
                   'home:greenhouse','home:cottage','home:workshop','woodland:glade'))

def landscape(state):
    """Explicit projection. Never serialize full snapshots, home, or organism IDs."""
    b=state['biosphere']; e=state['environment']; sky=e['sky']
    def body(o):
        return {k:o[k] for k in ('altitude','azimuth','phase') if k in o}
    plants = {}
    flowers = {}
    for o in b['organisms']:
        if o['guild'] == 'plant':
            plants.setdefault(o['habitat'], Counter())[o['species']] += 1
            if o.get('flowering'):
                flowers.setdefault(o['habitat'], Counter())[o['species']] += 1
    return {**{k:state[k] for k in ('tick','day','minute','rain_mm')},
            'outdoor_objects':__import__('workshop').public_objects(state),
            'environment':{'canopy':e['canopy'],'aquatic':{h:{'clarity':e['aquatic'][h]['clarity']} for h in ('pond','wetland')},'sky':{'sun':body(sky['sun']),
                'moon':body(sky['moon']),'stars':[body(o) for o in sky['stars']]}},
            'biosphere':{'season':b['season'],
                'plant_species_counts':plants,'flower_species_counts':flowers,
                'flower_counts':dict(Counter(o['habitat'] for o in b['organisms'] if o.get('flowering'))),
                'bird_sightings':[{'habitat':o['habitat']} for o in b['bird_sightings']]}}

def read_snapshot(path):
    # mode=ro and query_only provide an independent database-level write barrier.
    conn=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,timeout=5)
    try:
        conn.execute('PRAGMA query_only=ON'); conn.execute('BEGIN')
        return read_snapshot_db(conn)
    finally:conn.close()

def read_snapshot_db(conn):
    row=conn.execute('SELECT state FROM snapshots ORDER BY tick DESC LIMIT 1').fetchone()
    if row is None:raise ValueError('World has no snapshots')
    s=migrate(json.loads(row[0])); a=load(conn)
    home=conn.execute('SELECT home FROM domestic_actions WHERE tick=? ORDER BY seq DESC LIMIT 1',(s['tick'],)).fetchone()
    if home:s['home']=json.loads(home[0])
    from landwork import overlay
    return overlay(conn,s),project(conn,a,s['tick'],'public')

def public_resident(a):
    return {k:a[k] for k in ('active','name','pronouns','form','outdoors','site','activity','tick') if k in a}

class VisitorHandler(BaseHTTPRequestHandler):
    def page(self,file):
        return (ROOT/file).read_bytes()
    def source_snapshot(self):
        s,a=read_snapshot(self.server.database)
        return s,public_resident(a)
    def markers(self):
        import inquiry
        from contextlib import closing
        with closing(sqlite3.connect(Path(self.server.database).resolve().as_uri()+'?mode=ro',uri=True)) as db:
            db.execute('PRAGMA query_only=ON')
            return inquiry.rows(db,'marker',public=True)
    def letters(self):
        import peer_mail
        from contextlib import closing
        with closing(sqlite3.connect(Path(self.server.database).resolve().as_uri()+'?mode=ro',uri=True,timeout=5)) as db:
            db.execute('PRAGMA query_only=ON')
            return peer_mail.rows(db,public=True)
    def nature(self,species):
        return notebook(self.server.database,species)
    def survey(self,x,y):
        import exploration
        return exploration.survey(self.source_snapshot()[0],x,y)
    def projection(self,path,site=None):
        s,a=self.source_snapshot()
        if path=='/api/close':return microhabitat.scene(s,site)
        if path=='/api/now':return landscape(s)
        if path=='/api/ecology':return ecology(s)
        if path=='/api/shared-inventory':return inventory(s)
        if path=='/api/resident/public':return a
        return observe(s,site)
    def reply(self, data, kind='application/json; charset=utf-8', status=200, head=False):
        if not isinstance(data,bytes):data=json.dumps(data).encode('utf-8')
        self.send_response(status);self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        if not head:
            try:self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
    def read(self,head=False):
        try:
            url=urlsplit(self.path); p=url.path
            if p in CLOSE_PAGES:
                f,t=CLOSE_PAGES[p]
                return self.reply(self.page(f) if t=='text/html' else (ROOT/f).read_bytes(),t+'; charset=utf-8',head=head)
            if p=='/api/close':
                site=parse_qs(url.query).get('site',['woodland:canopy'])[0]
                if site not in microhabitat.SITES_CLOSE:return self.reply({'error':'unknown habitat patch'},status=400,head=head)
                return self.reply(self.projection(p,site),head=head)
            if p in ('/explore','/explore.js','/fieldstation.css'):
                f,t={'/explore':('explore.html','text/html'),'/explore.js':('explore.js','text/javascript'),'/fieldstation.css':('fieldstation.css','text/css')}[p]
                return self.reply(self.page(f) if t=='text/html' else (ROOT/f).read_bytes(),t+'; charset=utf-8',head=head)
            if p=='/api/map/markers':
                return self.reply(self.markers(),head=head)
            if p=='/api/explore':
                import exploration
                try:
                    q=parse_qs(url.query);return self.reply(self.survey(float(q['x'][0]),float(q['y'][0])),head=head)
                except (ValueError,KeyError,IndexError):return self.reply({'error':'Invalid map location'},status=400,head=head)
            if p in ('/letters','/letters.js'):
                file,kind={'/letters':('letters.html','text/html'),'/letters.js':('letters.js','text/javascript')}[p]
                return self.reply(self.page(file) if kind=='text/html' else (ROOT/file).read_bytes(),kind+'; charset=utf-8',head=head)
            if p=='/api/letters/shared':
                return self.reply(self.letters(),head=head)
            if p in ('/naturalist','/naturalist.js','/naturalist.css'):
                file,kind={'/naturalist':('naturalist.html','text/html'),'/naturalist.js':('naturalist.js','text/javascript'),'/naturalist.css':('naturalist.css','text/css')}[p]
                return self.reply(self.page(file) if kind=='text/html' else (ROOT/file).read_bytes(),kind+'; charset=utf-8',head=head)
            if p in PLATE_PATHS:
                asset=ROOT/p[1:]
                if not asset.is_file():return self.reply({'error':'not found'},status=404,head=head)
                return self.reply(asset.read_bytes(),'image/svg+xml' if p.endswith('.svg') else 'image/webp',head=head)
            if p in LANDSCAPE_PATHS | CLOSE_PATHS:
                asset=ROOT/p[1:]
                if not asset.is_file():return self.reply({'error':'not found'},status=404,head=head)
                return self.reply(asset.read_bytes(),'image/webp',head=head)
            if p=='/api/naturalist':
                try:return self.reply(self.nature(parse_qs(url.query).get('species',[None])[0]),head=head)
                except ValueError:return self.reply({'error':'Unknown species or unavailable records'},status=400,head=head)
            if p in ('/','/observatory','/world'):
                file='world.html' if p=='/world' else 'shared-observatory.html'
                return self.reply(self.page(file),'text/html; charset=utf-8',head=head)
            if p in ('/terrain-art.js','/landscape-art.js','/world-view.js','/shared-observatory.js','/geography.js','/resident-status.js'):return self.reply((ROOT/p[1:]).read_bytes(),'text/javascript; charset=utf-8',head=head)
            if p=='/bear-sprite.png':return self.reply((ROOT/p[1:]).read_bytes(),'image/png',head=head)
            if p=='/favicon.ico':return self.reply(b'',status=204,head=head)
            if p=='/api/map':return self.reply(MAP,head=head)
            if p=='/api/route':
                q=parse_qs(url.query)
                try:return self.reply(route(q.get('start',[''])[0],q.get('end',[''])[0]),head=head)
                except ValueError:return self.reply({'error':'unknown route'},status=400,head=head)
            if p not in ('/api/now','/api/observe','/api/resident/public','/api/ecology','/api/shared-inventory'):
                return self.reply({'error':'not found'},status=404,head=head)
            if p=='/api/observe':
                site=parse_qs(url.query).get('site',[''])[0]
                if site not in SITES or not SITES[site]['walkable']:return self.reply({'error':'unknown viewpoint'},status=400,head=head)
            return self.reply(self.projection(p,site if p=='/api/observe' else None),head=head)
        except (sqlite3.Error, OSError, ValueError, KeyError):
            return self.reply({'error':'landscape temporarily unavailable'},status=503,head=head)
    def do_GET(self):self.read()
    def do_HEAD(self):self.read(True)
    def deny(self):self.reply({'error':'read-only visitor service'},status=405)
    do_POST=do_PUT=do_PATCH=do_DELETE=do_OPTIONS=deny

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=8001);m=p.add_mutually_exclusive_group();m.add_argument('--agency-test',action='store_true');m.add_argument('--arrival-rehearsal',action='store_true');m.add_argument('--arrival-trial',action='store_true');args=p.parse_args()
    if not 1024<=args.port<=65535 or args.port==8000:p.error('Choose a non-operator port (default 8001)')
    from arrival import REHEARSAL_DB,TRIAL_DB
    path=REHEARSAL_DB if args.arrival_rehearsal else TRIAL_DB if args.arrival_trial else ROOT/'local'/'agency-test.sqlite3' if args.agency_test else DEFAULT_DB
    if not path.is_file():p.error('Start the corresponding FieldStation world first')
    with HTTPServer(('127.0.0.1',args.port),VisitorHandler) as server:
        server.database=path
        print(f'Read-only visitor view: http://127.0.0.1:{args.port}/ (Ctrl+C to stop)',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
