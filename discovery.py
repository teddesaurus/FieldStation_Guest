"""Read-only field measurements and a separate, transactional notebook ledger.
No agent yet; site selection is an operator test, not physical travel. Local operator
can inspect the SQLite file. No network or world-clock writes.
"""
import json, math, random, hashlib
from geography import SITES, GRAPH, observe, route
from ecology import HABITATS
from spatial import micro_weather
from library import catalog, read_book

INSTRUMENTS = {
 'thermometer': ('Field thermometer','Temperature at a trail patch'),
 'soil_probe': ('Soil moisture probe','Relative patch moisture, not volumetric water content'),
 'light_meter': ('Relative light meter','Relative modeled light, not lux'),
 'rain_gauge': ('Rain gauge','Catchment rainfall during the current 15-minute tick'),
 'oxygen_meter': ('Dissolved oxygen meter','Aquatic habitat proxy at accessible banks'),
 'clarity_tube': ('Clarity tube','Relative aquatic clarity proxy'),
 'compass': ('Compass and map','Bearing and route to another accessible site'),
 'binoculars': ('Binoculars','Conspicuous local birds in daylight; not a complete census'),
 'hand_lens': ('Hand lens','Conspicuous local plant and fungal forms in daylight'),
 'sky_chart': ('Sky chart and angle scale','Visible celestial positions in the fictional sky'),
}

def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS discovery_observations (id INTEGER PRIMARY KEY AUTOINCREMENT, tick INTEGER NOT NULL, record TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS discovery_notes (id INTEGER PRIMARY KEY AUTOINCREMENT, revision INTEGER NOT NULL, record TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS discovery_note_versions (note_id INTEGER NOT NULL, revision INTEGER NOT NULL, record TEXT NOT NULL, PRIMARY KEY(note_id,revision))')

def instrument_catalog():
    return [dict(id=k,name=v[0],description=v[1]) for k,v in INSTRUMENTS.items()]

def _site(site):
    if not isinstance(site,str) or site not in GRAPH: raise ValueError('Choose an accessible trail location')
    return SITES[site]

def measure(state, site, instrument, target=None):
    loc=_site(site)
    if not isinstance(instrument,str) or instrument not in INSTRUMENTS: raise ValueError('Unknown instrument')
    h,p=loc['habitat'],loc['patch']; v=state['habitats'][h]; env=state['environment']; tick=state['tick']
    s=observe(state,site)
    micro=micro_weather({h:dict(water=v['water']/HABITATS[h][0],light=v['light'],temperature=v['temperature'])},h,p)
    seed=int.from_bytes(hashlib.sha256(f'{tick}:{site}:{instrument}'.encode()).digest()[:8],'big'); rng=random.Random(seed)
    def reading(value,err,unit,lo=-math.inf,hi=math.inf):
        return dict(value=round(max(lo,min(hi,value+rng.uniform(-err,err))),2),unit=unit,noise_bound=err)
    if instrument=='thermometer': data=reading(micro['temperature'],.25,'°C')
    elif instrument=='soil_probe':
        if h=='pond': raise ValueError('Soil probe requires terrestrial soil or a wetland bank')
        data=reading(micro['water']*100,3,'relative %',0,100)
    elif instrument=='light_meter': data=reading(micro['light']*100,2,'relative %',0,100)
    elif instrument=='rain_gauge': data=reading(state['rain_mm'],.05 if state['rain_mm'] else 0,'mm per tick',0)
    elif instrument in ('oxygen_meter','clarity_tube'):
        if h not in ('wetland','pond'): raise ValueError('Water instrument requires an accessible wetland or pond bank')
        a=env['aquatic'][h]
        data=reading(a['oxygen'],.2,'illustrative mg/L',0,16) if instrument=='oxygen_meter' else reading(a['clarity']*100,3,'relative %',0,100)
    elif instrument=='compass':
        dest=_site(target); dx=dest['x']-loc['x'];dy=dest['y']-loc['y']
        data=dict(bearing_deg=round(math.degrees(math.atan2(dx,dy))%360,1) if dx or dy else None,straight_line_m=round(math.hypot(dx,dy),1),route=route(site,target) if target!=site else None,target=target)
    elif instrument in ('binoculars','hand_lens'):
        data={'detections':[],'condition':'daylight required'}
        if s['light']!='dark':
            guilds={'bird'} if instrument=='binoculars' else {'plant','fungus'}
            data={'detections':[], 'condition':'illustrative visible forms; not an exhaustive search'}
            for o in state['biosphere']['organisms']:
                if o['habitat']!=h or o['patch']!=p or o['guild'] not in guilds or o['stage']=='nestling':continue
                if rng.random() < (.55 if state['rain_mm'] else .85):
                    data['detections'].append(dict(form=o['species'].replace('_',' '),stage=o['stage'],flowering=bool(o.get('flowering')) if o['guild']=='plant' else None))
    else:
        sky=env['sky']; data={'objects':[],'condition':'rain obscures celestial observations' if state['rain_mm'] else 'above-horizon sky objects; local canopy may obstruct view'}
        if not state['rain_mm']:
            for name,obj in [('Sun',sky['sun']),('Moon',sky['moon'])]+[(None,x) for x in sky['stars']]:
                if obj['altitude']>0:
                    data['objects'].append(dict(label=name or 'unnamed star',altitude_deg=round(obj['altitude']+rng.uniform(-.5,.5),1),azimuth_deg=round((obj['azimuth']+rng.uniform(-.5,.5))%360,1),**({'illuminated_fraction':round(obj['illuminated'],2)} if name=='Moon' else {})))
    return dict(tick=tick,day=state['day'],minute=state['minute'],site=site,instrument=instrument,reading=data,provenance='simulated instrument; illustrative model and repeatable measurement noise')

def save_observation(db,state,request):
    if not isinstance(request,dict):raise ValueError('Observation request required')
    record=measure(state,request.get('site'),request.get('instrument'),request.get('target'))
    cur=db.execute('INSERT INTO discovery_observations(tick,record) VALUES (?,?)',(record['tick'],json.dumps(record)))
    return dict(id=cur.lastrowid,**record)

def _text(v,maxlen,required=False):
    if not isinstance(v,str) or len(v)>maxlen or (required and not v.strip()):raise ValueError('Invalid text length')
    return v.strip() if required else v

def save_note(db,tick,request):
    if not isinstance(request,dict):raise ValueError('Note request required')
    title=_text(request.get('title'),160,True); body=_text(request.get('body',''),24000)
    kind=request.get('kind','journal'); visibility=request.get('visibility','private')
    if kind not in ('journal','field','hypothesis','poetry','general') or visibility not in ('private','shared'):raise ValueError('Invalid note kind or visibility')
    obs=request.get('observation_ids',[]); books=request.get('book_ids',[])
    if not isinstance(obs,list) or len(obs)>100 or any(type(i)!=int or i<1 for i in obs):raise ValueError('Invalid observation references')
    if not isinstance(books,list) or len(books)>30 or any(not isinstance(i,str) for i in books):raise ValueError('Invalid book references')
    for i in set(obs):
        row=db.execute('SELECT record FROM discovery_observations WHERE id=?',(i,)).fetchone()
        if row is None:raise ValueError('Unknown observation reference')
        if visibility=='shared' and json.loads(row[0]).get('private_only'):raise ValueError('Close looks are private; use a separate shared note without linking this record')
    for i in books:read_book(i)
    id=request.get('id'); revision=request.get('revision'); created=tick
    if id is None:
        if revision is not None:raise ValueError('New notes have no revision')
        rev=1
    else:
        if type(id)!=int or type(revision)!=int:raise ValueError('Note ID and revision required')
        row=db.execute('SELECT revision,record FROM discovery_notes WHERE id=?',(id,)).fetchone()
        if row is None or row[0]!=revision:raise ValueError('Stale or unknown note revision')
        created=json.loads(row[1])['created_tick'];rev=revision+1
    record=dict(title=title,body=body,kind=kind,visibility=visibility,observation_ids=list(dict.fromkeys(obs)),book_ids=list(dict.fromkeys(books)),created_tick=created,updated_tick=tick)
    payload=json.dumps(record)
    if id is None:id=db.execute('INSERT INTO discovery_notes(revision,record) VALUES (?,?)',(rev,payload)).lastrowid
    else:db.execute('UPDATE discovery_notes SET revision=?,record=? WHERE id=?',(rev,payload,id))
    db.execute('INSERT INTO discovery_note_versions VALUES (?,?,?)',(id,rev,payload))
    return dict(id=id,revision=rev,**record)

def list_records(db, shared_only=False):
    notes=[dict(id=i,revision=r,**json.loads(v)) for i,r,v in db.execute('SELECT id,revision,record FROM discovery_notes ORDER BY id DESC')]
    if shared_only:
        private_ids={i for i,v in db.execute('SELECT id,record FROM discovery_observations') if json.loads(v).get('private_only')}
        notes=[n for n in notes if n['visibility']=='shared' and not private_ids.intersection(n['observation_ids'])];ids={i for n in notes for i in n['observation_ids']}
        obs=[dict(id=i,**json.loads(v)) for i,v in db.execute('SELECT id,record FROM discovery_observations ORDER BY id DESC') if i in ids and not json.loads(v).get('private_only')]
    else:obs=[dict(id=i,**json.loads(v)) for i,v in db.execute('SELECT id,record FROM discovery_observations ORDER BY id DESC')]
    return dict(notes=notes,observations=obs)

def note_versions(db,id):
    if type(id)!=int or id<1:raise ValueError('Invalid note ID')
    return [dict(id=id,revision=r,**json.loads(v)) for r,v in db.execute('SELECT revision,record FROM discovery_note_versions WHERE note_id=? ORDER BY revision',(id,))]
