"""Resident-facing, bounded discovery and reference queries.

The geographic reference is a supplied map, not an all-seeing ecological census.
Look/notice are restricted to the current location; no host or observer access.
Explicit pages keep records intact without silently chopping serialized JSON.
"""
import json
import math
from geography import GRAPH, SITES, ORIGINS, CELL, route
from home import STRUCTURES
from discovery import instrument_catalog
from library import search as book_search
from naturalist import NOTES
import creative, peer_mail, exploration, domestic, microhabitat

ACTIONS = {'look','notice','map_open','field_guide','browse_records','open_record','action_help','wander'}
QUERY_ACTIONS=(ACTIONS-{'wander'}) | microhabitat.QUERY_ACTIONS
ACTIONS |= microhabitat.ACTIONS
FIELD_BYTES=5000
CONTEXT_BYTES=32000
RECORD_KINDS=('projects','notes','observations','memories','messages','letters','inquiry','results','specimens')
HELP={
 'look_close':('Wonder','Outdoors when settled in an accessible habitat patch. Optional id for one locally detectable form. Read-only; no observation is saved.'),
 'keep_close':('Revisit','Save a current local close look privately; optional id, annotation, expected_tick, sketch_id and sketch_revision for a saved drawing.'),
 'revisit_tree':('Revisit','id of an oak; offset and limit optional. Only saved close looks and currently identifiable local oak; not remote monitoring.'),
 'collect_leaf':('Wonder','Optional annotation. Daylight terrestrial habitat only; transfers a tiny amount of mixed litter, not a live leaf or identified species.'),
 'press_leaf':('Make or ask','id of a collected specimen, optional annotation. Cottage studio only; preserves a representative specimen record.'),
 'return_leaf':('Wonder','id of a held specimen. Returns its mixed litter mass to the local terrestrial habitat.'),

 'look':('Here and belongings','scope optional (objects, food, groceries, instruments, books, windows, wardrobe, carried_objects, carried_furnishings, outdoor_objects, land_materials, gathered_wood, wall_art); query, offset, limit optional; id optional for an object/detail; detail_offset for a long detail; only current access.'),
 'notice':('Here and belongings','direction optional cardinal bearing N/NE/E/SE/S/SW/W/NW or degrees. Outside, local sight/sound/weather and visible landmarks; indoors, surroundings and actual window directions. No memory automatically saved.'),
 'map_open':('Wander','query optional, offset/limit optional; target optional named site ID for a route preview. A supplied geographic reference, not distant ecological surveillance.'),
 'field_guide':('Wonder','query optional common name or group, offset/limit optional, species optional model group ID for a reference entry. Generic natural history, not a census or a detection.'),
 'wander':('Wander','bearing degrees clockwise from north or N/NE/E/SE/S/SW/W/NW; distance_m (1–160). Outdoors only, stops at accessible coordinates. Like roam, must stay on walkable land. Optional wait/wake as with walk.'),
 'walk':('Wander','destination: known accessible site ID, from map_open or exits; outdoors only. Named-site route, must wait for arrival; choose wake.events=["arrival"] if wanted.'),
 'roam':('Wander','x,y metric coordinates on accessible land; outdoors only; use supplied map reference.'),
 'cancel_travel':('Wander','Kernel can return to departure point, but the current worker does not initiate decisions during travel. Choose shorter wander segments if desired.'),
 'room':('Here and belongings','room: an adjacent room ID in perception.adjacent_rooms, not a distant room. exit only from entrance room; enter at a named building entrance.'),
 'measure':('Wonder','instrument: carried instrument ID; target for compass; outdoors at named site. Take instruments in cottage studio. Saves an observation with ID.'),
 'inspect':('Wonder','No additional arguments; intentionally records actual local perception in episodic memory. Large result can be reopened by result ID. For a lighter non-recording look use notice or look.'),
 'browse_records':('Revisit','kind: projects/notes/observations/memories/messages/letters/inquiry/results/specimens, query optional, offset/limit optional. No match means no matching record. For results keep through_id from the first page when requesting later pages.'),
 'open_record':('Revisit','kind and id from browse_records, record_revision optional for notes/projects; offset optional. Follow next_offset for long records. If encoding=json-text, concatenate pages of the serialized record, not a new record each time.'),
 'action_help':('Discover','action_name optional. Without a name, lists groups of contextual discovery/reference actions. Other original actions are described in the system reference.'),
 'request':('Make or ask','text: a voluntary capability request to the caretaker, not a command or an automatic modification.'),
 'wait':('Rest','delay_ticks 1–96, or wake with after_ticks and/or events. No obligation to act; wait for rain, delivery, correspondence, or chosen time.'),
 'workshop_supply':('Make or ask','material: pine, hardwood or plywood; workroom only, free supplied stock.'),
 'fabricate':('Make or ask','id of object design, project_revision, material, use, optional position. Workroom only; check stock and geometry.'),
 'library_search':('Wonder','query, offset, limit, include_unstocked optional. Catalogue, not evidence an unstocked book is available.'),
 'read':('Wonder','book ID, chapter and offset optional; cottage studio; follow returned page cursors.'),
 'memory_open':('Revisit','id and offset optional; immutable memory record and source.'),
 'self_search':('Revisit','query, kind, include_archived, offset, limit; optional self-authored records.'),
}
SECTION_SCOPES=('objects','food','groceries','instruments','books','windows','wardrobe','carried_objects','carried_furnishings','outdoor_objects','land_materials','gathered_wood','wall_art')

def byte_size(v):
    return len(json.dumps(v,ensure_ascii=False,allow_nan=False).encode('utf-8'))

def text_preview(value, maximum=100):
    if not isinstance(value,str):return ''
    return value if len(value)<=maximum else value[:maximum-1]+'…'

def integer(v,lo,hi):
    if type(v)!=int or not lo<=v<=hi:raise ValueError('Invalid page offset or limit')
    return v

def query_text(q):
    v=q.get('query','')
    if not isinstance(v,str) or len(v)>300:raise ValueError('Invalid search query')
    return v.casefold().strip()

def page(items,q,max_bytes=FIELD_BYTES):
    """Items are bounded summaries; never silently discard a partial item."""
    offset=integer(q.get('offset',0),0,10**9)
    limit=integer(q.get('limit',8),1,20)
    result={'items':[],'total':len(items),'offset':offset,'next_offset':None}
    for item in items[offset:offset+limit]:
        candidate=dict(result,items=result['items']+[item],next_offset=offset+len(result['items'])+1)
        if byte_size(candidate)>max_bytes:
            if not result['items']:raise ValueError('Record summary exceeds page limit')
            break
        result['items'].append(item)
    end=offset+len(result['items'])
    result['next_offset']=end if end<len(items) else None
    return result

def matches(row,query):
    return not query or query in json.dumps(row,ensure_ascii=False).casefold()

def json_page(value,offset=0,budget=FIELD_BYTES):
    """Lossless explicitly paged JSON TEXT for a large value, with usable cursor.

    Escaping is counted in the envelope budget, including Unicode. Small objects
    remain typed values. Offsets are character offsets in the canonical text.
    """
    raw=json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    offset=integer(offset,0,len(raw))
    if offset==0 and byte_size(value)<=budget-220:
        return {'encoding':'json','value':value,'offset':0,'next_offset':None}
    lo,hi=offset,len(raw)
    while lo<hi:
        mid=(lo+hi+1)//2
        candidate={'encoding':'json-text','text':raw[offset:mid],'offset':offset,'next_offset':mid if mid<len(raw) else None,'length_chars':len(raw)}
        if byte_size(candidate)<=budget:lo=mid
        else:hi=mid-1
    if lo==offset and offset<len(raw):raise ValueError('Insufficient page budget')
    return {'encoding':'json-text','text':raw[offset:lo],'offset':offset,'next_offset':lo if lo<len(raw) else None,'length_chars':len(raw)}

def detail(row):
    # Don't pass remote household objects or the entire dwelling to a resident.
    return {k:row[k] for k in ('id','name','affordance','state','position','rotation','movable') if k in row}

def short_object(row):
    return {k:(text_preview(v,100) if isinstance(v,str) and k!='id' else v) for k,v in row.items() if k in ('id','name','affordance','position','rotation','movable','style','color','species','stage','usable_cm3','mass','grams','storage','chapter_count','available','title','author','description','kind','material','target_grams')}

def scopes(s,a,p):
    """Complete current scoped lists, not selected by the model or observer."""
    if a['travel']:return {}
    out={}
    for k in ('objects','carried_objects','carried_furnishings','outdoor_objects','gathered_wood','wall_art'):
        if k in p:out[k]=p[k]
    if 'wardrobe' in p:out['wardrobe']=p['wardrobe'].get('items',[])
    if 'windows' in p:out['windows']=[{'id':w,'name':w} for w in p['windows']]
    if 'instrument_kit' in p:out['instruments']=p['instrument_kit']
    if a['site']=='home:cottage' and a['room']=='studio':
        out['food']=[{k:l[k] for k in ('id','name','grams','storage') if k in l} for l in s['home']['domestic']['lots']]
        out['groceries']=[{'id':k,'name':k,'target_grams':s['home']['domestic']['order'].get(k,0),'storage':v[1]} for k,v in domestic.GROCERIES.items()]
        # Book search handles the supplied catalogue and paging itself.
        out['books']=p.get('books',[])
    if 'land_materials' in p and not a.get('position_m') and not SITES[a['site']].get('structure'):
        m=p['land_materials'];out['land_materials']=[dict(x,kind='tree') for x in m['trees']]+[dict(x,kind='deadwood') for x in m['deadwood']]+[{'id':sp,'name':sp,'kind':'plantable'} for sp in m['plantable']]
    return out

def adjacent(a):
    room=a['room'];building=SITES[a['site']].get('structure')
    if not room or not building:return []
    return [d['to'] if d['from']==room else d['from'] for d in STRUCTURES[building]['doors'] if room in (d['from'],d['to']) and 'outside' not in (d['from'],d['to'])]

def place_point(a):
    s=SITES[a['site']]
    return a.get('position_m') or [s['x'],s['y']]

def bearing(v):
    if isinstance(v,str):
        directions={'N':0,'NE':45,'E':90,'SE':135,'S':180,'SW':225,'W':270,'NW':315}
        if v.upper() in directions:return directions[v.upper()]
    if type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<360:raise ValueError('Bearing must be N/NE/E/SE/S/SW/W/NW or 0–359.999 degrees')
    return v

def wander_plan(a,q,tick):
    deg=bearing(q.get('bearing'));dist=q.get('distance_m')
    if type(dist) not in (int,float) or not math.isfinite(dist) or not 1<=dist<=160:raise ValueError('Choose 1–160 metres')
    x,y=place_point(a);ang=math.radians(deg)
    return exploration.walk_plan(a,x+dist*math.sin(ang),y+dist*math.cos(ang),tick)

def landmark(a,site):
    x,y=place_point(a);v=SITES[site];dx=v['x']-x;dy=v['y']-y
    return {'id':site,'distance_m':round(math.hypot(dx,dy),1),'bearing_deg':round(math.degrees(math.atan2(dx,dy))%360,1) if dx or dy else None}

def notice(s,a,p,q):
    result={'tick':s['tick'],'day':s['day'],'minute':s['minute'],'season':s['biosphere']['season'],'site':a['site'],'room':a['room'],'activity':a['activity']}
    if a['travel']:return dict(result,travel=a['travel'],note='Journey in progress; no intermediate sightline is simulated.')
    if a['room'] is not None:
        return dict(result,indoors=p.get('indoors'),windows=p.get('windows',[]),adjacent_rooms=adjacent(a),note='For a view beyond a window, use look_window with its actual direction. For objects, use look.')
    survey=p['survey'];heading=bearing(q['direction']) if 'direction' in q else None
    locations=[landmark(a,k) for k in survey.get('visible_sites',[]) if k in SITES]
    if heading is not None:
        locations=[v for v in locations if v['bearing_deg'] is None or abs((v['bearing_deg']-heading+180)%360-180)<=45]
    sky=s['environment']['sky']
    # No invented organisms, no astronomical claims beyond the modeled sky.
    lamp=[]
    for name,obj in [('sun',sky['sun']),('moon',sky['moon'])]:
        if obj['altitude']>0 and not s['rain_mm']:
            lamp.append({'name':name,'altitude_deg':round(obj['altitude'],1),'bearing_deg':round(obj['azimuth'],1)})
    # Recognition cues are derived only from groups already conspicuous in
    # this survey, at its recorded patch, in daylight. No rest-of-world census.
    loc=SITES.get(survey.get('proxy_site',a['site']),SITES[a['site']]);seen=survey.get('conspicuous_local_species',{})
    flowers={}
    if survey.get('light')!='dark':
        for o in s['biosphere']['organisms']:
            if o['species'] in seen and o['guild']=='plant' and o['habitat']==loc['habitat'] and o['patch']==loc['patch'] and o.get('flowering'):
                flowers[o['species']]=flowers.get(o['species'],0)+1
    return dict(result,position_m=place_point(a),survey=survey,landmarks=locations,sky=lamp,flowering_forms=flowers,
                sky_note='Above-horizon modeled sun/moon; local canopy can obstruct them; rain suppresses sky cues.',flowering_note='Actual flowering status among already conspicuous local plant groups; patch-level proxy, not precise detection.',
                direction=heading,note='Local patch-proxy survey; direction filters landmark bearings only. No continuous individual coordinates or distant census.')

def perception(s,a,p):
    """Guaranteed compact structural core. Full local items available via look."""
    base={'active':True,'site':a['site'],'room':a['room'],'activity':a['activity'],'position_m':place_point(a),
          'exits':p.get('exits',[]),'adjacent_rooms':adjacent(a),'inventory':list(a['carrying']),
          'at_entrance':bool(not a['travel'] and not a.get('position_m') and a['room'] is None and SITES[a['site']].get('structure')),
          'can_exit':bool(a['room'] and SITES[a['site']].get('structure') and STRUCTURES[SITES[a['site']]['structure']]['doors'][0]['to']==a['room']),
          'season':s['biosphere']['season'],'look':'Use look(scope,query,offset) for full current lists; map_open, notice, field_guide and action_help are optional.'}
    if a['travel']:return dict(base,travel=a['travel'])
    lists=scopes(s,a,p)
    base['sections']={k:{'count':p.get('book_count',len(v)) if k=='books' else len(v),'action':'look'} for k,v in lists.items()}
    for k in ('indoors','provisions','windows','wood_stock_cm3','rooms','survey'):
        if k in p:base[k]=p[k]
    # Potentially many singing birds: retain a small preview with the exact count.
    # notice gives the full local survey and its durable action result.
    if 'survey' in base:
        survey=dict(base['survey']);heard=survey.get('heard',[])
        survey['heard_count']=len(heard);survey['heard']=heard[:12];base['survey']=survey
    if 'wardrobe' in p:base['worn']=p['wardrobe'].get('worn',[])
    if 'objects' in lists:
        base['objects']=page([short_object(v) for v in lists['objects']],{'limit':6},2200)
    if 'instruments' in lists:base['instruments']=[short_object(v) for v in lists['instruments']]
    if 'food' in lists:base['grocery_catalog']='Free groceries and provisions; look(scope=food) lists lots; look(scope=groceries) lists orderable supplies.'
    if a.get('position_m'):base['off_trail']=True
    try:
        microhabitat.local_site(a)
        base['close_look']='Optional look_close for local patch forms; keep_close only if you choose to save one.'
    except ValueError:pass
    return base

def map_reference(a,q):
    term=query_text(q);result={'source':'supplied property map; metric x east, y north; no ecological census','position_m':place_point(a),'site':a['site'],'room':a['room'],'footprints':{k:{'origin_m':v,'side_m':CELL} for k,v in ORIGINS.items()}}
    target=q.get('target')
    if target is not None:
        if not isinstance(target,str) or target not in GRAPH:raise ValueError('Select two accessible trail sites.')
        result['target']=landmark(a,target)
        result['route']=route(a['site'],target)
        if a.get('position_m'):result['route_note']='Route starts at your nearest named site; off-trail return must be possible.'
        if a['room']:result['route_note']='Exit the building before walking.'
        return result
    items=[dict(id=k,habitat=v['habitat'],position_m=[v['x'],v['y']],elevation_m=v['z'],distance_m=landmark(a,k)['distance_m'],bearing_deg=landmark(a,k)['bearing_deg']) for k,v in SITES.items() if k in GRAPH and matches(k,term)]
    return dict(result,**page(items,q))

def guide(q):
    term=query_text(q)
    def entry(k,v):return dict(id=k,name=v[0],taxon=v[1],recognition=v[2],model=v[3],source='General reference for a modeled group, not proof of a local sighting.')
    if 'species' in q:
        k=q['species']
        if not isinstance(k,str) or k not in NOTES:raise ValueError('Unknown reference group')
        return entry(k,NOTES[k])
    return page([dict(id=k,name=v[0],taxon=v[1]) for k,v in NOTES.items() if matches([k,v[0],v[1]],term)],q)

def record(db,kind,ident,revision=None):
    if kind=='letters':return peer_mail.get(db,ident)
    ident=integer(ident,1,2**63-1)
    if kind=='projects':return creative.get(db,ident,revision)
    if kind=='specimens':return microhabitat.get_sample(db,ident)
    if kind=='notes':
        if revision is None:r=db.execute('SELECT revision,record FROM discovery_notes WHERE id=?',(ident,)).fetchone()
        else:r=db.execute('SELECT revision,record FROM discovery_note_versions WHERE note_id=? AND revision=?',(ident,integer(revision,1,2**63-1))).fetchone()
        if r:return dict(id=ident,revision=r[0],**json.loads(r[1]))
    elif kind=='observations':
        r=db.execute('SELECT record FROM discovery_observations WHERE id=?',(ident,)).fetchone()
        if r:return dict(id=ident,**json.loads(r[0]))
    elif kind=='memories':
        r=db.execute('SELECT tick,kind,data FROM resident_memory WHERE id=?',(ident,)).fetchone()
        if r:return dict(id=ident,tick=r[0],kind=r[1],**json.loads(r[2]))
    elif kind=='messages':
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='agency_inbox'").fetchone():raise ValueError('Unknown record or revision')
        r=db.execute('SELECT tick,text FROM agency_inbox WHERE id=?',(ident,)).fetchone()
        if r:return dict(id=ident,tick=r[0],text=r[1])
    elif kind=='inquiry':
        r=db.execute('SELECT kind,revision,data FROM inquiry WHERE id=?',(ident,)).fetchone()
        if r:return dict(id=ident,kind=r[0],revision=r[1],**json.loads(r[2]))
    elif kind=='results':
        r=db.execute('SELECT tick,action,result,rehearsal_only FROM agency_results WHERE call_id=?',(ident,)).fetchone()
        if r and r[3]:return dict(id=ident,tick=r[0],action=r[1],result=json.loads(r[2]))
    raise ValueError('Unknown record or revision')

def record_summaries(db,kind,term='',max_items=None,through_id=None):
    """Summaries are intentionally small, with full record and revision accessible."""
    if kind=='messages' and not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='agency_inbox'").fetchone():return []
    if kind=='projects':
        rows=db.execute('SELECT id,revision,tick,title,kind,visibility FROM creative_projects ORDER BY id DESC')
        items=({'id':i,'revision':r,'tick':t,'title':text_preview(title),'kind':k,'visibility':v} for i,r,t,title,k,v in rows if matches([title,k],term))
    elif kind=='notes':
        rows=db.execute('SELECT id,revision,record FROM discovery_notes ORDER BY id DESC')
        items=({'id':i,'revision':r,'title':text_preview(v.get('title')),'kind':v.get('kind'),'tick':v.get('updated_tick')} for i,r,raw in rows for v in [json.loads(raw)] if matches([v.get('title'),v.get('body'),v.get('kind')],term))
    elif kind=='specimens':
        items=({'id':v['id'],'tick':v['collected_tick'],'site':v['site'],'kind':v['kind'],'status':v['status']} for v in microhabitat.samples(db) if matches(v,term))
    elif kind=='observations':
        rows=db.execute('SELECT id,record FROM discovery_observations ORDER BY id DESC')
        items=({'id':i,'tick':v.get('tick'),'site':v.get('site'),'instrument':v.get('instrument')} for i,raw in rows for v in [json.loads(raw)] if matches(v,term))
    elif kind=='memories':
        rows=db.execute('SELECT id,tick,kind,data FROM resident_memory ORDER BY id DESC')
        items=({'id':i,'tick':t,'kind':k,'source':v.get('source'),'excerpt':text_preview(v.get('text') or json.dumps(v,ensure_ascii=False),100)} for i,t,k,raw in rows for v in [json.loads(raw)] if matches([k,v],term))
    elif kind=='messages':
        rows=db.execute('SELECT id,tick,text FROM agency_inbox ORDER BY id DESC')
        items=({'id':i,'tick':t,'excerpt':text_preview(v,100)} for i,t,v in rows if matches(v,term))
    elif kind=='letters':
        rows=db.execute('SELECT id,tick,direction,body,published FROM peer_letters ORDER BY rowid DESC')
        items=({'id':i,'tick':t,'direction':direction,'published':bool(p),'excerpt':text_preview(v,100)} for i,t,direction,v,p in rows if matches(v,term))
    elif kind=='inquiry':
        rows=db.execute('SELECT id,kind,revision,data FROM inquiry ORDER BY id DESC')
        items=({'id':i,'kind':k,'revision':r,'title':text_preview(v.get('title'))} for i,k,r,raw in rows for v in [json.loads(raw)] if matches(v,term))
    elif kind=='results':
        rows=db.execute('SELECT call_id,tick,action FROM agency_results WHERE rehearsal_only=1 AND call_id<=? ORDER BY call_id DESC',(through_id if through_id is not None else 2**63-1,))
        items=({'id':i,'tick':t,'action':k} for i,t,k in rows if matches(k,term))
    else:raise ValueError('Unknown record collection')
    if max_items is not None:
        from itertools import islice
        return list(islice(items,max_items))
    return list(items)

def setup(db):
    microhabitat.setup(db)
    db.execute('CREATE TABLE IF NOT EXISTS agency_results(call_id INTEGER PRIMARY KEY,tick INTEGER NOT NULL,action TEXT NOT NULL,result TEXT NOT NULL,rehearsal_only INTEGER NOT NULL)')

def query(db,s,a,p,q):
    k=q['action']
    if k in microhabitat.QUERY_ACTIONS:return microhabitat.query(db,s,a,q)
    if k=='action_help':
        name=q.get('action_name')
        if name is not None:
            if not isinstance(name,str) or name not in HELP:raise ValueError('Use a listed reference action or the original system action reference')
            return {'action':name,'group':HELP[name][0],'arguments':HELP[name][1]}
        return {'groups':{g:[n for n,v in HELP.items() if v[0]==g] for g in dict.fromkeys(v[0] for v in HELP.values())},'note':'These are optional reference and access actions, not a list of assignments.'}
    if k=='notice':return notice(s,a,p,q)
    if k=='map_open':return map_reference(a,q)
    if k=='field_guide':return guide(q)
    if k in ('browse_records','open_record'):
        kind=q.get('kind')
        if not isinstance(kind,str) or kind not in RECORD_KINDS:raise ValueError('Unknown record collection')
        if k=='browse_records':
            through=None
            if kind=='results':
                latest=db.execute('SELECT coalesce(max(call_id),0) FROM agency_results WHERE rehearsal_only=1').fetchone()[0]
                through=integer(q.get('through_id',latest),0,latest)
            result=dict(kind=kind,**page(record_summaries(db,kind,query_text(q),through_id=through),q))
            if through is not None:result['through_id']=through
            return result
        rev=q.get('record_revision')
        if rev is not None and kind not in ('projects','notes'):raise ValueError('Revision only applies to project or note history')
        row=record(db,kind,q.get('id'),rev)
        return dict(kind=kind,id=q.get('id'),revision=row.get('revision'),**json_page(row,q.get('offset',0)))
    scope=q.get('scope','objects')
    if not isinstance(scope,str) or scope not in SECTION_SCOPES:raise ValueError('Choose a listed local section')
    lists=scopes(s,a,p)
    if scope not in lists:return {'scope':scope,'available':False,'note':'Not accessible at the current location. See perception.sections.'}
    if scope=='books':
        return dict(scope=scope,available=True,**book_search(q.get('query',''),q.get('offset',0),min(integer(q.get('limit',8),1,20),12),False))
    term=query_text(q)
    if 'id' in q:
        if 'expected_tick' in q and q['expected_tick']!=s['tick'] or 'expected_domestic_revision' in q and q['expected_domestic_revision']!=s['home']['domestic']['revision']:
            raise ValueError('Local detail changed; inspect again')
        ident=q['id']
        for row in lists[scope]:
            if row.get('id')==ident:
                return dict(scope=scope,tick=s['tick'],domestic_revision=s['home']['domestic']['revision'],id=ident,**json_page(row,q.get('detail_offset',0)))
        raise ValueError('Object is not within reach')
    return dict(scope=scope,tick=s['tick'],available=True,**page([short_object(v) for v in lists[scope] if matches(v,term)],q))
