"""Resident disturbances and coarse woody material; actual organism IDs, toy mass units."""
import json, math
from copy import deepcopy
from geography import SITES
from ecology import clip
from environment import canopy
from biosphere import spawn,SPECIES
from spatial import fungal_links,bird_sightings
import workshop

CM3_PER_MASS=1000  # intentionally illustrative, not a physical biomass conversion

def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS ecological_actions (seq INTEGER PRIMARY KEY AUTOINCREMENT,tick INTEGER NOT NULL,event TEXT NOT NULL,state TEXT NOT NULL)')

def overlay(db,s):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ecological_actions'").fetchone():return s
    row=db.execute('SELECT state FROM ecological_actions WHERE tick=? ORDER BY seq DESC LIMIT 1',(s['tick'],)).fetchone()
    if row:s.update(json.loads(row[0]))
    return s

def candidates(s,a):
    loc=SITES[a['site']];b=s['biosphere'];h,p=loc['habitat'],loc['patch']
    return {'trees':[dict(id=o['id'],species=o['species'],stage=o['stage'],mass=o['mass']) for o in b['organisms'] if o['species']=='oak' and o['habitat']==h and o['patch']==p], 'deadwood':[dict(id=o['id'],mass=o['mass'],usable_cm3=math.floor(o['mass']*CM3_PER_MASS)) for o in b.get('deadwood',[]) if o['habitat']==h and o['patch']==p], 'plantable':[sp for sp,(g,homes,*_) in SPECIES.items() if g=='plant' and h in homes]}

def action(db,s,a,q):
    if a['room'] is not None or SITES[a['site']].get('structure'):raise ValueError('Use an outdoor habitat trail site')
    b=deepcopy(s['biosphere']);h=deepcopy(s['home']);env=deepcopy(s['environment']);hab=deepcopy(s['habitats']);loc=SITES[a['site']];H,P=loc['habitat'],loc['patch'];k=q['action'];pool=b.setdefault('deadwood',[])
    if k=='plant':
        sp=q.get('species')
        if not isinstance(sp,str) or sp not in candidates(s,a)['plantable']:raise ValueError('Unsuitable plant for this habitat')
        o=spawn(b,sp,H,s['tick'],preferred_patch=P)
        if not o or o['patch']!=P:raise ValueError('No available niche in this patch')
        event=dict(kind='planting',id=o['id'],species=sp,habitat=H,patch=P,parent_id=None);result={'organism_id':o['id'],'source':'freely supplied propagule'}
    else:
        oid=q.get('id')
        if type(oid)!=int:raise ValueError('Use a recorded organism ID')
        if len(h.get('gathered_wood',[]))>=12:raise ValueError('Carry gathered wood to the workshop first')
        if k=='fell_tree':
            o=next((o for o in b['organisms'] if o['id']==oid and o['species']=='oak' and o['habitat']==H and o['patch']==P),None)
            if not o:raise ValueError('No such living local oak')
            take=math.floor(o['mass']*.6*CM3_PER_MASS);b['organisms'].remove(o)
            pool.append(dict(id=oid,habitat=H,patch=P,mass=o['mass']-take/CM3_PER_MASS))
            event=dict(kind='death',id=oid,species='oak',habitat=H,patch=P,reason='resident harvest',parent_id=o.get('parent_id'))
        else:
            o=next((o for o in pool if o['id']==oid and o['habitat']==H and o['patch']==P),None)
            if not o:raise ValueError('No such local deadwood record')
            take=q.get('cm3')
            if type(take)!=int or not 1<=take<=math.floor(o['mass']*CM3_PER_MASS):raise ValueError('Invalid deadwood quantity')
            o['mass']-=take/CM3_PER_MASS
            if o['mass']<.001:b['litter'][H]+=o['mass'];pool.remove(o)
            event=dict(kind='deadwood collection',id=oid,species='oak',habitat=H,patch=P,cm3=take)
        if take:
            h.setdefault('gathered_wood',[]).append(dict(material='hardwood',cm3=take,source={'kind':k,'organism_id':oid,'site':a['site'],'tick':s['tick']}))
            workshop.commit(db,s,h,k)
        result={'wood_cm3':take,'organism_id':oid,'source':k}
    for key,v in hab.items():
        v['cover']=clip(sum(o['mass'] for o in b['organisms'] if o['habitat']==key and o['guild']=='plant')/12);v['litter']=clip(b['litter'][key]/8)
        if key in env['soil']:env['soil'][key]['organic']=v['litter']
    env['canopy']=canopy(b)
    b['fungal_links']=[x for x in b.get('fungal_links',[]) if x.get('a') in {o['id'] for o in b['organisms']} and x.get('b') in {o['id'] for o in b['organisms']}]
    b['bird_sightings']=bird_sightings(dict(s,biosphere=b))
    state=dict(biosphere=b,environment=env,habitats=hab,plant_cover=sum(v['cover'] for v in hab.values())/5)
    db.execute('INSERT INTO ecological_actions(tick,event,state) VALUES (?,?,?)',(s['tick'],json.dumps(event),json.dumps(state)))
    return result

def deposit(db,s,a):
    workshop.require_room(a);h=deepcopy(s['home']);lots=h.get('gathered_wood',[])
    if len(h['objects'])+len(lots)>1000:raise ValueError('Storage capacity reached')
    for i,lot in enumerate(lots):workshop.add_stock(h,lot['material'],lot['cm3'],lot['source'],i)
    total=sum(lot['cm3'] for lot in lots);h['gathered_wood']=[]
    if total:workshop.commit(db,s,h,'deposit_wood')
    return {'deposited_cm3':total}
