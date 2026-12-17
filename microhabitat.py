"""Close-range, patch-proxy views and voluntary private field records.

The composition is illustrative: the model tracks individuals and microsites,
not exact centimetre positions, fungal fruiting bodies, or individual leaves.
No action is necessary to sustain the resident or to unlock a view.
"""
import json
from copy import deepcopy
from geography import GRAPH,SITES
from exploration import locate
from spatial import micro_weather
from ecology import HABITATS,clip
from naturalist import NOTES

SITES_CLOSE=tuple(k for k in GRAPH if not SITES[k].get('structure'))
QUERY_ACTIONS={'look_close','revisit_tree'}
WRITE_ACTIONS={'keep_close','collect_leaf','press_leaf','return_leaf'}
ACTIONS=QUERY_ACTIONS|WRITE_ACTIONS
LEAF_MASS=.002  # illustrative mixed litter mass units, not grams or a verified leaf
MAX_SAMPLES=128

def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS field_specimens (id INTEGER PRIMARY KEY AUTOINCREMENT, record TEXT NOT NULL)')

def local_site(a):
    if a['travel'] or a['room'] is not None:raise ValueError('Look closely while settled outdoors')
    # A wander point is tied to the actual closest ecological patch, not the
    # named route node of a previous journey.
    loc=locate(*a['position_m'],walkable=True) if a.get('position_m') else SITES[a['site']]
    if loc['id'] not in SITES_CLOSE:raise ValueError('Choose an outdoor habitat patch, not a building entrance')
    return loc

def phase(state):
    sky=state['environment']['sky'];alt=sky['sun']['altitude']
    if alt<=-6:return 'night'
    morning=state['minute']<720
    if alt<10:return 'dawn' if morning else 'dusk'
    return 'day'

def scene(state,site,position=None):
    """Read-only ecological projection for a named accessible patch.
    position is only supplied internally for current resident wander coordinates.
    """
    if not isinstance(site,str) or site not in SITES_CLOSE:raise ValueError('Choose an accessible habitat patch')
    loc=SITES[site]
    if position is not None and locate(*position,walkable=True)['id']!=site:raise ValueError('Position does not match this patch')
    h,p=loc['habitat'],loc['patch'];b=state['biosphere'];env=state['environment'];v=state['habitats'][h]
    m=micro_weather({h:dict(water=v['water']/HABITATS[h][0],light=v['light'],temperature=v['temperature'])},h,p)
    light=env['sky']['sun']['altitude'];rain=state['rain_mm'];period=phase(state);aquatic=h in ('pond','wetland')
    clarity=env['aquatic'][h]['clarity'] if aquatic else None
    # At night no species identification is claimed. Immature insects, hidden
    # birds, dormant understorey or opaque-water organisms are not exposed as
    # visible forms. This is an intentionally conservative detection proxy.
    forms=[]
    if light>0:
        for o in sorted(b['organisms'],key=lambda x:x['id']):
            if o['habitat']!=h or o['patch']!=p:continue
            sp,stage=o['species'],o['stage'];zone='ground'
            if sp not in NOTES or stage in ('egg','pupa','larva','nestling','fledgling'):continue
            if o['guild']=='bird':continue
            if o['guild']=='plant':
                if sp=='oak':zone='tree' if stage=='adult' else 'ground'
                elif sp=='pondweed':
                    if not aquatic or clarity<.32 or m['light']<.1:continue
                    zone='water'
                elif o.get('dormant'):continue
            elif sp=='oyster_fungus':zone='ground'
            elif sp=='earthworm':
                if m['water']<.48 or (rain<=0 and m['light']>.65):continue
            elif sp in ('field_mouse','grasshopper','bumblebee','dragonfly','frog','snail'):
                if sp=='snail' or sp=='dragonfly' and stage=='aquatic_nymph':
                    if not aquatic or clarity<.45 or m['light']<.1:continue
                    zone='water'
                elif sp=='dragonfly' and (rain>0 or m['temperature']<10):continue
                elif sp in ('grasshopper','bumblebee') and (rain>0 or m['temperature']<12):continue
                if sp=='field_mouse' and m['light']>.55:continue
                if sp=='dragonfly' and stage=='adult':zone='air'
                if sp=='frog' and stage!='adult':continue  # juvenile form not specified
            else:continue
            item={k:o[k] for k in ('id','species','stage','age','mass') if k in o}
            item.update(zone=zone,flowering=bool(o.get('flowering')),dormant=bool(o.get('dormant')))
            # A fungal colony is an ecological record, not proof of fruiting.
            if sp=='oyster_fungus':item['cue']='representative fungal form; fruiting not modeled'
            forms.append(item)
    ids={x['id'] for x in forms}
    developments=[{k:e[k] for k in ('id','species','stage','kind') if k in e} for e in b.get('events',[]) if e.get('kind') in ('development','germination') and e.get('id') in ids]
    litter=b['litter'][h]
    deadwood=[{k:w[k] for k in ('id','mass') } for w in b.get('deadwood',[]) if w['habitat']==h and w['patch']==p and w['mass']>0] if light>0 else []
    return {'tick':state['tick'],'day':state['day'],'minute':state['minute'],'season':b['season'],'site':site,'habitat':h,'patch':p,
            'position_m':list(position) if position is not None else [loc['x'],loc['y']],
            'surface':'water' if aquatic else 'earth','period':period,
            'conditions':{'temperature_c':round(m['temperature'],1),'relative_moisture':round(m['water'],3),'relative_light':round(m['light'],3),
                          'sun_altitude':round(light,2),'moon_altitude':round(env['sky']['moon']['altitude'],2),'moon_illuminated':round(env['sky']['moon'].get('illuminated',0),3),
                          'rain_mm':rain,'canopy':env['canopy'] if h=='woodland' else 0,'clarity':clarity,'oxygen':env['aquatic'][h]['oxygen'] if aquatic else None},
            'litter_mass':round(litter,5),'litter_scope':'habitat-level mixed litter, not an individual fallen leaf record',
            'deadwood':deadwood,'forms':forms,'developments':developments,'development_tick':b.get('last_daily_tick'),
            'note':'Illustrative local patch forms, not a literal view or complete detection. Positions, fruiting, leaf identity, surface ripples and atmospheric effects are illustrative.'}

def current(s,a):
    loc=local_site(a)
    return scene(s,loc['id'],a.get('position_m'))

def get_sample(db,i):
    if type(i)!=int or not 1<=i<=2**63-1:raise ValueError('Choose a recorded specimen ID')
    row=db.execute('SELECT record FROM field_specimens WHERE id=?',(i,)).fetchone()
    if not row:raise ValueError('Unknown specimen')
    return dict(id=i,**json.loads(row[0]))

def samples(db):
    return [dict(id=i,**json.loads(v)) for i,v in db.execute('SELECT id,record FROM field_specimens ORDER BY id DESC')]

def observations(db):
    return [dict(id=i,**v) for i,raw in db.execute('SELECT id,record FROM discovery_observations ORDER BY id DESC') for v in [json.loads(raw)] if v.get('instrument')=='close_look' and v.get('private_only') is True]

def query(db,s,a,q):
    k=q['action']
    if k=='look_close':
        r=current(s,a)
        if 'id' in q:
            ident=q['id']
            if type(ident)!=int:raise ValueError('Choose a visible individual ID')
            found=next((o for o in r['forms'] if o['id']==ident),None)
            if not found:raise ValueError('Individual not identified in this local close look')
            r['forms']=[found];r['developments']=[e for e in r['developments'] if e['id']==ident]
        return r
    if k!='revisit_tree':raise ValueError('Unknown field query')
    ident=q.get('id')
    if type(ident)!=int or not 1<=ident<=2**63-1:raise ValueError('Choose a recorded oak ID')
    offset=q.get('offset',0);limit=q.get('limit',10)
    if type(offset)!=int or offset<0 or type(limit)!=int or not 1<=limit<=20:raise ValueError('Invalid visit page')
    visits=[]
    for rec in observations(db):
        r=rec['reading'];o=next((o for o in r['forms'] if o['species']=='oak' and o['id']==ident),None)
        if o:visits.append({'observation_id':rec['id'],'tick':rec['tick'],'day':rec['day'],'site':r['site'],'position_m':r['position_m'],'season':r['season'],'oak':o})
    local=None
    try:
        r=current(s,a);o=next((o for o in r['forms'] if o['species']=='oak' and o['id']==ident),None)
        if o:local={'tick':r['tick'],'site':r['site'],'position_m':r['position_m'],'oak':o}
    except ValueError:pass
    return {'tree_id':ident,'visits':visits[offset:offset+limit],'total':len(visits),'offset':offset,'next_offset':offset+limit if offset+limit<len(visits) else None,'current_local':local,
            'note':'Only your own saved close looks and an identifiable current local oak. Absence of a detection does not establish death or absence elsewhere.'}

def _text(v,n):
    if not isinstance(v,str) or len(v)>n:raise ValueError('Invalid field annotation')
    return v

def keep(db,s,a,q):
    r=current(s,a)
    if 'expected_tick' in q and (type(q['expected_tick'])!=int or q['expected_tick']!=s['tick']):raise ValueError('World time changed; look again or save a new observation')
    if 'id' in q:
        ident=q['id']
        if type(ident)!=int or not any(o['id']==ident for o in r['forms']):raise ValueError('Individual not identified in this local close look')
        r['forms']=[o for o in r['forms'] if o['id']==ident];r['developments']=[e for e in r['developments'] if e['id']==ident]
    record={k:r[k] for k in ('tick','day','minute','site')}
    record.update(instrument='close_look',reading=r,private_only=True,annotation=_text(q.get('annotation',''),6000),provenance='current patch-proxy close look; annotation is resident-authored, not ecological evidence')
    # A separately created drawing can be attached later via the private
    # commonplace book. A pinned sketch here is never invented automatically.
    if 'sketch_id' in q or 'sketch_revision' in q:
        import creative
        i,v=q.get('sketch_id'),q.get('sketch_revision')
        if type(i)!=int or type(v)!=int:raise ValueError('Use a saved drawing ID and revision')
        sketch=creative.get(db,i,v)
        if sketch['kind']!='drawing':raise ValueError('Attach a drawing project')
        record['sketch']={'id':i,'revision':v}
    cur=db.execute('INSERT INTO discovery_observations(tick,record) VALUES (?,?)',(s['tick'],json.dumps(record)))
    return dict(id=cur.lastrowid,**record)

def _litter_transfer(db,s,loc,delta,kind):
    h=loc['habitat'];b=deepcopy(s['biosphere']);hab=deepcopy(s['habitats']);env=deepcopy(s['environment'])
    if b['litter'][h]+delta<0:raise ValueError('Not enough modeled mixed litter for a sample')
    b['litter'][h]+=delta;hab[h]['litter']=clip(b['litter'][h]/8)
    if h in env['soil']:env['soil'][h]['organic']=hab[h]['litter']
    state=dict(biosphere=b,habitats=hab,environment=env,plant_cover=s['plant_cover'])
    # No species or individual ID is attached: the pool is not taxon resolved.
    event=dict(kind=kind,habitat=h,patch=loc['patch'],litter_delta=delta)
    db.execute('INSERT INTO ecological_actions(tick,event,state) VALUES (?,?,?)',(s['tick'],json.dumps(event),json.dumps(state)))

def action(db,s,a,q):
    k=q['action']
    if k=='keep_close':return keep(db,s,a,q)
    if k=='collect_leaf':
        loc=local_site(a);h=loc['habitat']
        if h not in ('woodland','meadow','garden') or s['environment']['sky']['sun']['altitude']<=0:raise ValueError('Choose a terrestrial patch in daylight')
        if sum(x['status']!='returned' for x in samples(db))>=MAX_SAMPLES:raise ValueError('Field specimen drawer is full; return a sample if desired')
        data={'kind':'mixed fallen leaf-like litter','status':'unpressed','collected_tick':s['tick'],'site':loc['id'],'habitat':h,'patch':loc['patch'],
              'position_m':a.get('position_m') or [loc['x'],loc['y']],'mass_units':LEAF_MASS,'annotation':_text(q.get('annotation',''),6000),
              'provenance':'Illustrative leaf-like specimen from mixed habitat litter; no verified species or parent tree.'}
        _litter_transfer(db,s,loc,-LEAF_MASS,'litter specimen collection')
        ident=db.execute('INSERT INTO field_specimens(record) VALUES (?)',(json.dumps(data),)).lastrowid
        return dict(id=ident,**data)
    data=get_sample(db,q.get('id'));ident=data.pop('id')
    if data['status']=='returned':raise ValueError('This specimen was already returned')
    if k=='press_leaf':
        if a['site']!='home:cottage' or a['room']!='studio' or a['travel']:raise ValueError('Press a specimen at the cottage field desk')
        if data['status']!='unpressed':raise ValueError('Specimen is already pressed')
        data.update(status='pressed',pressed_tick=s['tick'],press_note=_text(q.get('annotation',''),6000))
    elif k=='return_leaf':
        loc=local_site(a)
        if loc['habitat'] not in ('woodland','meadow','garden'):raise ValueError('Return mixed litter to a terrestrial patch')
        _litter_transfer(db,s,loc,data['mass_units'],'litter specimen return')
        data.update(status='returned',returned_tick=s['tick'],returned_site=loc['id'])
    else:raise ValueError('Unknown specimen action')
    db.execute('UPDATE field_specimens SET record=? WHERE id=?',(json.dumps(data),ident))
    return dict(id=ident,**data)

def desk(db,offset=0):
    if type(offset)!=int or offset<0:raise ValueError('Invalid field desk page')
    o,s=observations(db),samples(db);n=12
    return {'observations':o[offset:offset+n],'specimens':s[offset:offset+n],
            'observation_count':len(o),'specimen_count':len(s),'offset':offset,
            'next_offset':offset+n if offset+n<max(len(o),len(s)) else None}

def sketch_artifact(db,observation_id):
    if type(observation_id)!=int or not 1<=observation_id<=2**63-1:raise ValueError('Invalid observation ID')
    row=db.execute('SELECT record FROM discovery_observations WHERE id=?',(observation_id,)).fetchone()
    if not row:raise ValueError('Unknown close observation')
    rec=json.loads(row[0]);link=rec.get('sketch')
    if not rec.get('private_only') or rec.get('instrument')!='close_look' or not link:raise ValueError('No linked drawing')
    import creative
    p=creative.get(db,link['id'],link['revision'])
    if p['kind']!='drawing':raise ValueError('No linked drawing')
    return creative.artifact(p)
