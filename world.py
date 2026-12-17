"""Fieldstation: deterministic world kernel, independent of any language model."""
import json, math, random, sqlite3
from pathlib import Path
from contextlib import contextmanager
from biosphere import initialize as migrate_landscape, advance as step_landscape
from home import initialize_home, advance_home
import domestic
import discovery
import creative
import resident
import peer_mail, landwork, workcode, inquiry, intellectual, wake, storage

def migrate(s):
    return domestic.initialize(initialize_home(migrate_landscape(s)))

SEED = 4187
MINUTES_PER_TICK = 15
DEFAULT_DB = Path(__file__).parent / 'local' / 'world.sqlite3'

def initial():
    return {'tick': 0, 'day': 1, 'minute': 360, 'air_c': 12.0, 'rain_mm': 0.0,
            'soil_water': 0.55, 'pond_level': 0.65, 'plant_cover': 0.18}

def advance(s):
    s=migrate(s)
    return workcode.advance(domestic.advance(s, advance_home(s, step_landscape(s))))

class World:
    def __init__(self, path=DEFAULT_DB):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS snapshots (tick INTEGER PRIMARY KEY, state TEXT NOT NULL)')
            storage.setup(db)
            discovery.setup(db)
            creative.setup(db)
            resident.setup(db)
            peer_mail.setup(db)
            landwork.setup(db)
            inquiry.setup(db)
            intellectual.setup(db)
            wake.setup(db)
            db.execute('CREATE TABLE IF NOT EXISTS domestic_actions (seq INTEGER PRIMARY KEY AUTOINCREMENT, tick INTEGER NOT NULL, request TEXT NOT NULL, home TEXT NOT NULL)')
            if db.execute('SELECT 1 FROM snapshots LIMIT 1').fetchone() is None:
                db.execute('INSERT INTO snapshots VALUES (?,?)',(0,json.dumps(domestic.coherent_layout(migrate(initial())))))
    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=15)
        try:
            with db:
                yield db
        finally:
            db.close()
    def _current(self, db):
        s=migrate(json.loads(db.execute('SELECT state FROM snapshots ORDER BY tick DESC LIMIT 1').fetchone()[0]))
        row=db.execute('SELECT home FROM domestic_actions WHERE tick=? ORDER BY seq DESC LIMIT 1',(s['tick'],)).fetchone()
        if row: s['home']=json.loads(row[0])
        return landwork.overlay(db,domestic.coherent_layout(domestic.home_layout(s)))
    def latest(self):
        with self.connect() as db:
            db.execute('BEGIN')
            return self._current(db)
    def domestic_action(self,request):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            state=domestic.apply(self._current(db),request)
            db.execute('INSERT INTO domestic_actions(tick,request,home) VALUES (?,?,?)',(state['tick'],json.dumps(request),json.dumps(state['home'])))
            return state
    def domestic_history(self,limit=50):
        with self.connect() as db:
            return [{'seq':seq,'tick':tick,'request':json.loads(req)} for seq,tick,req in reversed(db.execute('SELECT seq,tick,request FROM domestic_actions ORDER BY seq DESC LIMIT ?',(limit,)).fetchall())]
    def discovery_records(self, shared_only=False):
        with self.connect() as db:
            return discovery.list_records(db,shared_only)
    def discovery_action(self,request):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if not isinstance(request,dict):raise ValueError('Action object required')
            state=self._current(db)
            if request.get('action')=='observe':return discovery.save_observation(db,state,request)
            if request.get('action')=='note':return discovery.save_note(db,state['tick'],request)
            raise ValueError('Unknown discovery action')
    def discovery_versions(self,id):
        with self.connect() as db:
            return discovery.note_versions(db,id)
    def creative_projects(self,shared=False):
        with self.connect() as db:return creative.list_projects(db,shared)
    def creative_versions(self,id):
        with self.connect() as db:return creative.versions(db,id)
    def creative_artifact(self,id,revision=None):
        with self.connect() as db:p=creative.get(db,id,revision)
        return creative.artifact(p)
    def creative_action(self,request):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if not isinstance(request,dict):raise ValueError('Action object required')
            state=self._current(db)
            if request.get('action')=='save':return creative.save(db,state['tick'],request)
            if request.get('action')=='place':
                p=creative.get(db,request.get('id'))
                if request.get('revision')!=p['revision']:raise ValueError('Stale project revision')
                state,oid=creative.place(state,p,request)
                db.execute('INSERT INTO domestic_actions(tick,request,home) VALUES (?,?,?)',(state['tick'],json.dumps(dict(request,action='create_object',object_id=oid)),json.dumps(state['home'])))
                return {'object_id':oid,'domestic_revision':state['home']['domestic']['revision']}
            raise ValueError('Unknown creative action')
    def resident_view(self,audience='public'):
        with self.connect() as db:
            db.execute('BEGIN')
            s=self._current(db); a=resident.load(db)
            result=resident.project(db,a,s['tick'],audience)
            if audience=='self' and a:
                result['perception']=resident.perception(db,s,a)
                result['memories']=resident.records(db)
            if audience=='caretaker':result['messages']=resident.caretaker_messages(db)
            return result
    def resident_action(self,request):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            return resident.action(db,self._current(db),request)
    def step(self):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            state=self._current(db)
            state=advance(state)
            a=resident.load(db)
            if a:resident.settle(db,a,state['tick'])
            wake.refresh(db,state)
            db.execute('INSERT INTO snapshots VALUES (?,?)',(state['tick'],json.dumps(state)))
            if state['tick'] % storage.INTERVAL == 0:
                storage.archive_batch(db)
            return state
    def history(self, limit=96):
        if type(limit) is not int or limit < 0:
            raise ValueError('Nonnegative integer history limit required')
        with self.connect() as db:
            db.execute('BEGIN')
            return storage.history(db,limit)
