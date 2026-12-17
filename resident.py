"""Embodiment test kernel. No autonomous model, no claims of subjective experience.
Local operator endpoints are not authenticated public services.
"""
import json, math
from geography import GRAPH, SITES, route, observe
from home import STRUCTURES
import domestic, discovery, creative, peer_mail, workshop, landwork, home_life, exploration, inquiry, intellectual
from library import catalog, read_book, section
import self_form, continuity, world_access, microhabitat

ROOMS={k:{r['id'] for level in v['levels'].values() for r in level} for k,v in STRUCTURES.items()}

def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS resident_state (id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS resident_events (id INTEGER PRIMARY KEY AUTOINCREMENT, tick INTEGER NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS resident_memory (id INTEGER PRIMARY KEY AUTOINCREMENT, tick INTEGER NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL)')
    continuity.setup(db)
    world_access.setup(db)

def load(db):
    row=db.execute('SELECT data FROM resident_state WHERE id=1').fetchone()
    return json.loads(row[0]) if row else None

def save(db,a):
    db.execute('INSERT OR REPLACE INTO resident_state VALUES(1,?)',(json.dumps(a),))

def record(db,tick,kind,data):
    return db.execute('INSERT INTO resident_events(tick,kind,data) VALUES(?,?,?)',(tick,kind,json.dumps(data))).lastrowid

def memory(db,tick,kind,data):
    return db.execute('INSERT INTO resident_memory(tick,kind,data) VALUES(?,?,?)',(tick,kind,json.dumps(data))).lastrowid

def text(v,n=2000):
    if not isinstance(v,str) or not v.strip() or len(v)>n:raise ValueError('Nonempty text within limit required')
    return v.strip()

def settle(db,a,tick):
    trip=a['travel']
    if trip and tick>=trip['arrive_tick']:
        a.update(site=trip['destination'],room=None,travel=None,activity='idle',public_activity='outside',revision=a['revision']+1)
        a['position_m']=trip.get('position_m')
        a.pop('form_cue',None)
        event=record(db,tick,'arrival',{'site':a['site']})
        memory(db,tick,'episodic',{'source':'action result','event_id':event,'site':a['site'],'text':'Arrived at destination.'})
        save(db,a)
    return a

def project(db,a,tick,audience):
    if not a:return {'active':False,'test_actor':True}
    private=a['room'] in ('bath','linen') or a['activity']=='private'
    base={'active':True,'test_actor':True,'name':a['name'],'pronouns':a['pronouns'],'form':'upright teddy bear','tick':tick}
    if audience=='public':
        return dict(base,outdoors=not private and a['room'] is None and not a['travel'],site=None if private or a['travel'] or a.get('position_m') else a['site'],activity='unavailable' if private else 'walking' if a['travel'] else a['public_activity'])
    if audience=='caretaker':
        work=a['work'] if not private and a['site']=='home:workshop' and a['activity']=='working' else None
        return dict(base,site=None if private or a['travel'] else a['site'],activity='unavailable' if private else a['activity'],work=creative.get(db,work['id'],work['revision']) if work else None)
    return dict(a,active=True,test_actor=True,tick=tick)

def perception(db,s,a):
    if not a:return {'active':False}
    if a['travel']:return {'active':True,'activity':'walking','destination':a['travel']['destination'],'arrive_tick':a['travel']['arrive_tick']}
    site=a['site']; room=a['room']; building=SITES[site].get('structure')
    out={'active':True,'site':site,'room':room,'exits':[e['end'] for e in GRAPH[site]],'inventory':a['carrying']}
    out['carried_objects']=[{'id':o['id'],'name':o['name'],'state':o['state']} for o in s['home'].get('carried_objects',[])]
    if room is None:
        out['survey']=exploration.survey(s,*a['position_m']) if a.get('position_m') else observe(s,site)
        out['position_m']=a.get('position_m') or [SITES[site]['x'],SITES[site]['y']]
        out['land_materials']=landwork.candidates(s,a)
        out['gathered_wood']=s['home'].get('gathered_wood',[])
        out['outdoor_objects']=[o for o in s['home'].get('outdoor_objects',[]) if o['site']==site]
    else:
        out['indoors']=s['home']['indoors'][building]
        out['objects']=[{'id':o['id'],'name':o['name'],'affordance':o['affordance'],'state':o['state'],'position':o['position'],'rotation':o['rotation'],'movable':o['movable']} for o in s['home']['objects'] if o['structure']==building and o['room']==room]
        out['rooms']=sorted(ROOMS[building])
        out['wardrobe']=home_life.wardrobe(s['home']);out['carried_furnishings']=[{'id':o['id'],'name':o['name']} for o in s['home'].get('carried_furnishings',[])]
        if building=='cottage' and room in ('studio','attic'):out['windows']=[v['direction'] for v in home_life.windows(s,room)];out['wall_art']=[{'id':o['id'],'position':o['position']} for o in s['home'].get('wall_art',[]) if o['room']==room]
        if building=='workshop':out['wood_stock_cm3']=workshop.stock(s['home'])
        if building=='cottage' and room=='studio':
            out['provisions']={'meal':'free ready meal','water':'free drinking water','firewood':'free supplied fuel','shelter':'background 18 C minimum after a world tick'}
            books=catalog();out['books']=books[:16];out['book_count']=len(books);out['instrument_kit']=discovery.instrument_catalog()
    return out

def records(db,limit=100):
    return [{'id':i,'tick':t,'kind':k,**json.loads(d)} for i,t,k,d in db.execute('SELECT id,tick,kind,data FROM resident_memory ORDER BY id DESC LIMIT ?',(limit,))]

def action(db,s,req):
    if not isinstance(req,dict):raise ValueError('Action object required')
    k=req.get('action'); tick=s['tick']; a=load(db)
    if k=='activate':
        if a:raise ValueError('Test actor already exists')
        a=dict(name=None,pronouns='they/them',site='home:cottage',room='studio',travel=None,activity='idle',public_activity='at home',work=None,carrying=[],revision=0,created_tick=tick)
        save(db,a);return {'resident':project(db,a,tick,'self'),'result':{'status':'test actor initialized'}}
    if not a:raise ValueError('Initialize the test actor first')
    a=settle(db,a,tick)
    if type(req.get('revision'))!=int or req['revision']!=a['revision']:raise ValueError('Stale resident revision; refresh')
    if a['travel'] and k not in ('remember','identity','cancel_travel'):raise ValueError('Travel in progress; wait for world time or cancel')
    site=a['site'];room=a['room'];building=SITES[site].get('structure'); result={}; log={}
    if a.get('position_m') and k in ('fell_tree','collect_deadwood','plant','install_object','carry_object','use_object','share_object','measure'):
        raise ValueError('Return to an established site for this action')
    if k in world_access.QUERY_ACTIONS:
        return {'resident':project(db,a,tick,'self'),'result':world_access.query(db,s,a,perception(db,s,a),req)}
    if k not in (self_form.ACTIONS | continuity.ACTIONS) and k not in ('identity','remember','request','message','public_activity'):
        a.pop('form_cue',None)
    if k in self_form.ACTIONS:
        result=self_form.action(a,req,tick)
    elif k in continuity.ACTIONS:
        result=continuity.action(db,s,a,req)
    elif k in microhabitat.WRITE_ACTIONS:
        result=microhabitat.action(db,s,a,req)
    elif k in intellectual.ACTIONS:
        result=intellectual.action(db,s,a,req)
    elif k in ('map_mark','research_save','research_analyze','book_note','inquiry_list'):
        result=inquiry.action(db,s,a,req)
    elif k in ('roam','wander'):
        if room is not None:raise ValueError('Exit the building first')
        a['travel']=world_access.wander_plan(a,req,tick) if k=='wander' else exploration.walk_plan(a,req.get('x'),req.get('y'),tick);a['activity']='walking';result=a['travel'];log={'destination':a['travel']['destination']}
    elif k=='walk':
        if room is not None:raise ValueError('Exit the building first')
        dest=req.get('destination');r=route(site,dest)
        if dest==site and not a.get('position_m'):raise ValueError('Already here')
        if a.get('position_m'):r['minutes']+=math.hypot(a['position_m'][0]-SITES[site]['x'],a['position_m'][1]-SITES[site]['y'])/60
        a['travel']={'destination':dest,'route':r['sites'],'depart_tick':tick,'arrive_tick':tick+max(1,math.ceil(r['minutes']/15))};a['activity']='walking';result=a['travel'];log={'destination':dest}
    elif k=='cancel_travel':
        if not a['travel']:raise ValueError('Not traveling')
        a.update(travel=None,activity='idle',public_activity='resting');result={'status':'returned to departure node (prototype)'}
    elif k=='enter':
        if room is not None or building is None or a.get('position_m'):raise ValueError('Enter from building entrance')
        a.update(room=STRUCTURES[building]['doors'][0]['to'],activity='idle',public_activity='indoors',work=None)
    elif k=='exit':
        if room is None:raise ValueError('Already outdoors')
        if room!=STRUCTURES[building]['doors'][0]['to']:raise ValueError('Return to entrance room first')
        a.update(room=None,activity='idle',public_activity='outside',work=None)
    elif k=='room':
        dest=req.get('room')
        if room is None or dest not in ROOMS[building] or not any({d['from'],d['to']}=={room,dest} for d in STRUCTURES[building]['doors']):raise ValueError('Use an adjoining interior room')
        a.update(room=dest,activity='private' if dest=='bath' else 'idle',public_activity='indoors',work=None)
    elif k=='identity':
        if 'name' in req:a['name']=None if req['name'] is None else text(req['name'],80)
        if 'pronouns' in req:a['pronouns']=text(req['pronouns'],60)
    elif k=='remember':
        kind=req.get('kind');
        if kind not in ('episodic','semantic','procedural','relational'):raise ValueError('Unknown memory category')
        evidence=req.get('evidence',[])
        if not isinstance(evidence,list) or len(evidence)>20 or any(type(i)!=int or not db.execute('SELECT 1 FROM resident_memory WHERE id=?',(i,)).fetchone() for i in evidence):raise ValueError('Invalid memory references')
        result={'memory_id':memory(db,tick,kind,{'text':text(req.get('text')),'source':'self report / interpretation','evidence':evidence})}
    elif k=='inspect':
        result=perception(db,s,a); result['memory_id']=memory(db,tick,'episodic',{'source':'local perception','observation':result.copy()})
    elif k=='measure':
        if room is not None:raise ValueError('Field measurements require outdoors')
        tool=req.get('instrument')
        if tool not in a['carrying']:raise ValueError('Collect the instrument first')
        result=discovery.save_observation(db,s,{'site':site,'instrument':tool,'target':req.get('target')});memory(db,tick,'episodic',{'source':'instrument','observation_id':result['id'],'reading':result})
    elif k=='take_instrument' or k=='return_instrument':
        if site!='home:cottage' or room!='studio':raise ValueError('Instrument kit is in cottage studio')
        tool=req.get('instrument')
        if tool not in discovery.INSTRUMENTS:raise ValueError('Unknown instrument')
        if k=='take_instrument' and tool not in a['carrying']:a['carrying'].append(tool)
        if k=='return_instrument' and tool in a['carrying']:a['carrying'].remove(tool)
    elif k=='read':
        if site!='home:cottage' or room!='studio':raise ValueError('Starter books are on the cottage shelves')
        # Return bounded reading pages; a mark is explicit, not automatic progress.
        result=section(req.get('book'),req.get('chapter',0),req.get('offset',0))
        a['activity']='reading';a['public_activity']='reading';memory(db,tick,'episodic',{'source':'book access','book':req.get('book')})
    elif k=='note':
        result=discovery.save_note(db,tick,req.get('note'))
    elif k=='create':
        if room is None or room=='bath':raise ValueError('Use an indoor workspace')
        result=creative.save(db,tick,req.get('project'));a.update(activity='working',public_activity='tinkering' if building=='workshop' else 'working',work={'id':result['id'],'title':result['title'],'kind':result['kind'],'revision':result['revision']})
    elif k=='place_design':
        if room is None or room=='bath':raise ValueError('Enter a workspace first')
        q=req.get('placement'); p=creative.get(db,req.get('id'))
        if not isinstance(q,dict) or req.get('project_revision')!=p['revision'] or q.get('structure')!=building or q.get('zone') not in STRUCTURES[building]['zones'] or domestic._room(building,q['zone'])!=room:raise ValueError('Use current room and project revision')
        q=dict(q,domestic_revision=s['home']['domestic']['revision']);new,oid=creative.place(s,p,q)
        db.execute('INSERT INTO domestic_actions(tick,request,home) VALUES (?,?,?)',(tick,json.dumps({'action':'create_object','object_id':oid}),json.dumps(new['home'])));result={'object_id':oid}
    elif k=='peer_send':
        result=peer_mail.send(db,tick,req)
    elif k=='peer_publish':
        result=peer_mail.publish(db,req)
    elif k=='fabricate':
        result=workshop.fabricate(db,s,a,req);a.update(activity='working',public_activity='tinkering',work=None)
    elif k=='workshop_supply':
        result=workshop.supply(db,s,a,req)
    elif k in ('carry_object','install_object','use_object'):
        result=workshop.transfer(db,s,a,req)
    elif k in ('fell_tree','collect_deadwood','plant'):
        result=landwork.action(db,s,a,req)
    elif k=='deposit_wood':
        result=landwork.deposit(db,s,a)
    elif k in ('modify_object','disassemble_object','program_object','press_object','pause_object','share_object'):
        result=workshop.manage(db,s,a,req)
    elif k in ('look_window','wear','remove_garment','sew_garment','fabric_supply','carry_furnishing','place_furnishing','hang_art','remove_art'):
        result=home_life.action(db,s,a,req)
        if k=='look_window':memory(db,tick,'episodic',{'source':'window observation','observation':result})
    elif k=='public_activity':
        a['public_activity']=text(req.get('text'),100)
    elif k in ('sleep','sit','stand'):
        if site!='home:cottage' or room!='studio':raise ValueError('Use the cottage studio')
        place={'sleep':'bed','stand':'kitchen'}.get(k,req.get('place'))
        allowed={'sleep':{'bed':'bed'},'sit':{'chair':'soft armchair','table':'dining chair'},'stand':{'kitchen':'worktop'}}
        name=allowed[k].get(place) if isinstance(place,str) else None
        if not name or not any(o['structure']=='cottage' and o['room']=='studio' and o['name']==name for o in s['home']['objects']):raise ValueError('Choose available furniture')
        activity={'sleep':'sleeping','sit':'sitting','stand':'standing'}[k]
        a.update(activity=activity,public_activity=activity,pose_place=place,work=None)
        result={'place':place}
    elif k=='rest':
        a.update(activity='resting',public_activity='resting',work=None)
    elif k=='domestic':
        q=req.get('request');
        if not isinstance(q,dict) or room is None:raise ValueError('Domestic action requires indoor access')
        sub=q.get('action')
        if sub=='bath':
            if room!='bath':raise ValueError('Bath is private and in bathroom')
            a.update(activity='private',public_activity='unavailable')
        elif sub in ('move','decorate','switch','wash','cook'):
            o=next((o for o in s['home']['objects'] if o['id']==q.get('id')),None)
            if not o or o['structure']!=building or o['room']!=room:raise ValueError('Object is not within reach')
            if sub=='move' and (q.get('structure')!=building or q.get('zone') not in STRUCTURES[building]['zones'] or domestic._room(building,q.get('zone'))!=room):raise ValueError('Prototype supports rearrangement within current room only')
        elif sub in ('order','deliveries','store','consume','discard','provision'):
            if building!='cottage' or room!='studio':raise ValueError('Use cottage kitchen')
        elif sub=='finish':
            if building!='cottage' or q.get('room')!=room:raise ValueError('Use current cottage room')
        else:raise ValueError('Unknown domestic action')
        q=dict(q,revision=s['home']['domestic']['revision']);new=domestic.apply(s,q)
        db.execute('INSERT INTO domestic_actions(tick,request,home) VALUES (?,?,?)',(tick,json.dumps(q),json.dumps(new['home'])));result={'status':'applied'}
        if sub=='cook':a.update(activity='cooking',public_activity='cooking',work=None)
        if sub=='provision':
            result={'status':'supplied','kind':q['kind']}
            if q['kind']=='meal':a.update(activity='eating',public_activity='eating',pose_place='table',work=None)
        if sub=='consume':a.update(activity='eating',public_activity='eating',pose_place='table',work=None)
    elif k in ('request','message'):
        result={'event_id':record(db,tick,k,{'text':text(req.get('text')),'audience':'caretaker'})}
    else:raise ValueError('Unknown resident action')
    a['revision']+=1; save(db,a)
    # Never copy private note content or bath action arguments into the general event ledger.
    if k not in (intellectual.PRIVATE_ACTIONS | self_form.ACTIONS | continuity.ACTIONS | microhabitat.WRITE_ACTIONS) and k not in ('remember','note','request','message','peer_send','peer_publish') and a['room']!='bath':
        eid=record(db,tick,k,log if a['room']!='bath' else {})
        if k in ('walk','enter','exit','room','domestic','create','rest','sleep','sit','stand') and a['room']!='bath':memory(db,tick,'episodic',{'source':'action result','event_id':eid,'text':k,'site':a['site'],'room':a['room']})
    return {'resident':project(db,a,tick,'self'),'result':result}

def caretaker_messages(db):
    return [{'id':i,'tick':t,'kind':k,**json.loads(d)} for i,t,k,d in db.execute("SELECT id,tick,kind,data FROM resident_events WHERE kind IN ('request','message') ORDER BY id DESC LIMIT 100")]
