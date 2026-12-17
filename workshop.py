"""Bounded fabrication from supplied wood. Geometry and volume are abstractions."""
from copy import deepcopy
import math
import creative
from geography import GRAPH, SITES

MATERIALS=('pine','hardwood','plywood')
USES=('display','seat','surface','container')

def expand(data):
    # Optional repeat blocks provide code-like procedural design without execution.
    parts=list(creative.rows(data.get('parts',[]),64))
    repeats=[]
    for r in creative.rows(data.get('repeat',[]),32):
        count=creative.integer(r.get('count'),1,64)
        step=creative.vector(r.get('step'),3,-4,4)
        p=r.get('part')
        if not isinstance(p,dict):raise ValueError('Repeat requires a part')
        at=creative.vector(p.get('at'),3,0,4);size=creative.vector(p.get('size'),3,.01,4);c=creative.color(p.get('color','#ae8b61'))
        if len(parts)+count>64:raise ValueError('Expanded design exceeds 64 parts')
        for i in range(count):parts.append(dict(at=[round(a+i*b,9) for a,b in zip(at,step)],size=size,color=c))
        repeats.append(dict(count=count,step=step,part=dict(at=at,size=size,color=c)))
    return parts,repeats

def estimate(p):
    if p['kind']!='object' or not p['data']['parts']:raise ValueError('Nonempty object design required')
    # Sum individual solid parts, including overlaps; 10% allowance, rounded upward.
    return math.ceil(sum(math.prod(q['size']) for q in p['data']['parts'])*1_000_000*1.1)

def stock(h):
    return {m:sum(int(o['state'].get('remaining_cm3',int(o['state']['length_mm']*o['state']['width_mm']*o['state']['thickness_mm']/1000))) for o in h['objects'] if o['structure']=='workshop' and o['state'].get('material')==m and all(k in o['state'] for k in ('length_mm','width_mm','thickness_mm'))) for m in MATERIALS}

def require_room(a):
    if a['site']!='home:workshop' or a['room']!='workroom':raise ValueError('Use the workshop workroom')

def commit(db,s,h,action,oid=None):
    import json
    d=h['domestic'];d['revision']+=1;d['last_action']=dict(tick=s['tick'],action=action,revision=d['revision'])
    db.execute('INSERT INTO domestic_actions(tick,request,home) VALUES (?,?,?)',(s['tick'],json.dumps({'action':action,'object_id':oid}),json.dumps(h)))

def fabricate(db,s,a,req):
    require_room(a);p=creative.get(db,req.get('id'))
    if req.get('project_revision')!=p['revision']:raise ValueError('Stale project revision')
    m=req.get('material','pine');use=req.get('use','display')
    if m not in MATERIALS or use not in USES:raise ValueError('Unknown material or use')
    need=estimate(p);available=stock(s['home'])[m]
    if need>available:raise ValueError(f'Need {need} cm³; {available} cm³ available. Free stock can be requested.')
    if not all(any(o['name']==name and o['structure']=='workshop' and o['room']=='workroom' for o in s['home']['objects']) for name in ('workbench','hand saw','hammer')):raise ValueError('Workshop tools unavailable')
    if len(s['home']['objects'])+len(s['home'].get('outdoor_objects',[]))+len(s['home'].get('carried_objects',[]))>=1000:raise ValueError('Object capacity reached')
    pos=req.get('position',[2.5,2.0]);new,oid=creative.place(s,p,dict(domestic_revision=s['home']['domestic']['revision'],structure='workshop',zone='workroom',position=pos))
    h=new['home']; sources=consume(h,m,need)
    o=next(o for o in h['objects'] if o['id']==oid);o['affordance']=use;o['state'].update(fabricated=True,material=m,material_cm3=need,use_count=0,parts=deepcopy(p['data']['parts']),provenance=sources,object_revision=1,shared=False)
    # creative.place already incremented the revision; commit exactly once.
    h['domestic']['revision']-=1;commit(db,s,h,'fabricate',oid)
    return {'object_id':oid,'material_cm3':need,'stock_cm3':stock(h)[m],'use':use}

def supply(db,s,a,req):
    require_room(a);m=req.get('material','pine')
    if m not in MATERIALS:raise ValueError('Unknown material')
    h=deepcopy(s['home']);target=40000;available=stock(h)[m];amount=max(0,target-available)
    if amount:
        if len(h['objects'])>=1000:raise ValueError('Object capacity reached')
        oid=f"supplied-wood-{h['domestic']['revision']+1}"
        h['objects'].append(dict(id=oid,name=m+' supplied stock',structure='workshop',room='workroom',zone='storage',movable=False,affordance='material',position=[4,1],rotation=0,state=dict(material=m,length_mm=1000,width_mm=1000,thickness_mm=40,remaining_cm3=amount)))
        commit(db,s,h,'workshop_supply',oid)
    return {'material':m,'received_cm3':amount,'stock_cm3':available+amount,'cost':0}

def transfer(db,s,a,req):
    h=deepcopy(s['home']); indoor=h['objects'];outdoor=h.setdefault('outdoor_objects',[]);carried=h.setdefault('carried_objects',[])
    k=req['action'];oid=req.get('id');building=SITES[a['site']].get('structure');room=a['room']
    if room=='bath':raise ValueError('Private room unavailable')
    if k=='carry_object':
        source=indoor if room else outdoor
        o=next((o for o in source if o['id']==oid and o['state'].get('fabricated') and (o['structure']==building and o['room']==room if room else o['site']==a['site'])),None)
        if not o:raise ValueError('Fabricated object is not here')
        if len(carried)>=4 or max(o['state']['dimensions_m'])>2:raise ValueError('Transport capacity exceeded')
        source.remove(o);carried.append(o)
    elif k=='install_object':
        o=next((o for o in carried if o['id']==oid),None)
        if not o:raise ValueError('Object is not being carried')
        if room:
            from home import STRUCTURES
            import domestic
            zone=req.get('zone');pos=creative.vector(req.get('position'),2,0,8)
            if zone not in STRUCTURES[building]['zones'] or domestic._room(building,zone)!=room:raise ValueError('Choose a zone in the current room')
            rect=next(r['rect'] for lev in STRUCTURES[building]['levels'].values() for r in lev if r['id']==room);w,d,z=o['state']['dimensions_m']
            if not(rect[0]<=pos[0] and rect[1]<=pos[1] and pos[0]+w<=rect[0]+rect[2] and pos[1]+d<=rect[1]+rect[3] and z<=2.5):raise ValueError('Object exceeds room bounds')
            o.update(structure=building,room=room,zone=zone,position=pos);o.pop('site',None);indoor.append(o)
        else:
            if a['site'] not in GRAPH:raise ValueError('Use an accessible site')
            o.update(structure=None,room=None,zone=None,position=[0,0],site=a['site']);outdoor.append(o)
        carried.remove(o)
    else:
        source=indoor if room else outdoor
        o=next((o for o in source if o['id']==oid and o['state'].get('fabricated') and (o['structure']==building and o['room']==room if room else o['site']==a['site'])),None)
        if not o or o['affordance']!='seat':raise ValueError('An installed fabricated seat is required')
        o['state']['use_count']+=1;a.update(activity='sitting',public_activity='resting',pose_place='custom',work=None)
    commit(db,s,h,k,oid);return {'object_id':oid,'status':k}

def view(s,db=None):
    h=s['home'];result= {'stock_cm3':stock(h),'objects':[dict(id=o['id'],name=o['name'],location=o.get('site') or o.get('structure'),use=o['affordance'],state=o['state'],position=o['position'],room=o['room']) for o in h['objects']+h.get('outdoor_objects',[]) if o['state'].get('fabricated')], 'carried':[{'id':o['id'],'name':o['name']} for o in h.get('carried_objects',[])]}

    result['lighting']=h['indoors']['workshop']['daylight'];result['gathered_wood']=h.get('gathered_wood',[]);result['stock_lots']=[{'id':o['id'],'material':o['state']['material'],'remaining_cm3':o['state'].get('remaining_cm3',int(o['state']['length_mm']*o['state']['width_mm']*o['state']['thickness_mm']/1000)),'source':o['state'].get('source',{'kind':'supplied'})} for o in h['objects'] if o['structure']=='workshop' and o['state'].get('material') in MATERIALS and all(k in o['state'] for k in ('length_mm','width_mm','thickness_mm'))]
    if db is not None:
        for o in result['objects']:
            st=o['state']
            try:o['parts']=parts_for(db,st)
            except ValueError:o['parts']=[]
    return result

def parts_for(db,st):
    if 'parts' in st:return deepcopy(st['parts'])
    return creative.get(db,st['design_id'],st['design_revision'])['data']['parts']

def consume(h,m,need):
    if need>stock(h)[m]:raise ValueError('Insufficient wood; free stock may be requested')
    sources=[]
    for o in h['objects']:
        st=o['state']
        if o['structure']=='workshop' and st.get('material')==m and all(k in st for k in ('length_mm','width_mm','thickness_mm')):
            v=st.get('remaining_cm3',int(st['length_mm']*st['width_mm']*st['thickness_mm']/1000));take=min(v,need);st['remaining_cm3']=v-take;need-=take
            if take:sources.append({'cm3':take,'source':deepcopy(st.get('source',{'kind':'supplied','stock_id':o['id']}))})
            if not need:break
    return sources

def add_stock(h,m,amount,source,i=0):
    if not amount:return
    if len(h['objects'])>=1000:raise ValueError('Storage capacity reached')
    oid=f"recovered-{h['domestic']['revision']+1}-{i}"
    h['objects'].append(dict(id=oid,name=m+' reclaimed stock',structure='workshop',room='workroom',zone='storage',movable=False,affordance='material',position=[4,1],rotation=0,state=dict(material=m,length_mm=1000,width_mm=1000,thickness_mm=40,remaining_cm3=amount,source=source)))

def public_objects(s):
    # Only explicitly shared installed geometry, no names, program, provenance or use history.
    return [{'site':o['site'],'parts':deepcopy(o['state']['parts'])} for o in s['home'].get('outdoor_objects',[]) if o['state'].get('shared') and o['state'].get('parts')]

def manage(db,s,a,q):
    import workcode
    k=q['action'];h=deepcopy(s['home']);building=SITES[a['site']].get('structure');room=a['room']
    if room=='bath':raise ValueError('Private room unavailable')
    source=h['objects'] if room else h.get('outdoor_objects',[])
    o=next((o for o in source if o['id']==q.get('id') and o['state'].get('fabricated') and (o['structure']==building and o['room']==room if room else o['site']==a['site'])),None)
    if not o:raise ValueError('Installed fabricated object must be within reach')
    st=o['state'];parts=parts_for(db,st);m=st['material'];result={'object_id':o['id']}
    if k in ('modify_object','disassemble_object','program_object'):require_room(a)
    if k=='modify_object':
        original=deepcopy(parts); replacements={}; additions=[]
        for e in creative.rows(q.get('edits'),64):
            if 'index' in e:
                i=creative.integer(e['index'],0,len(original)-1)
                if i in replacements:raise ValueError('Duplicate edit index')
                replacements[i]=None if e.get('remove') is True else e.get('part')
                if replacements[i] is None and e.get('remove') is not True:raise ValueError('Replacement part required')
            else:additions.append(e.get('part'))
        changed=[v for v in replacements.values() if v is not None]+additions
        changed=creative.validate('object',{'parts':changed})['parts']
        need=math.ceil(sum(math.prod(p['size']) for p in changed)*1_000_000*1.1)
        removed=math.floor(sum(math.prod(original[i]['size']) for i in replacements)*1_000_000*.8)
        final=[replacements.get(i,p) for i,p in enumerate(original) if replacements.get(i,p) is not None]+additions
        final=creative.validate('object',{'parts':final})['parts']
        if not final:raise ValueError('Use disassemble for an empty object')
        dims=[max(p['at'][i]+p['size'][i] for p in final) for i in range(3)]
        if o['position'][0]+dims[0]>5 or o['position'][1]+dims[1]>4 or dims[2]>2.5:raise ValueError('Object exceeds workshop bounds')
        src=consume(h,m,need);add_stock(h,m,removed,{'kind':'reclaimed','object_id':o['id']})
        st.update(parts=final,dimensions_m=dims,material_cm3=math.ceil(sum(math.prod(p['size']) for p in final)*1_000_000*1.1),provenance=st.get('provenance',[])+src,object_revision=st.get('object_revision',1)+1)
        result.update(added_cm3=need,recovered_cm3=removed,object_revision=st['object_revision'])
    elif k=='disassemble_object':
        recovered=math.floor(sum(math.prod(p['size']) for p in parts)*1_000_000*.8);source.remove(o);add_stock(h,m,recovered,{'kind':'reclaimed','object_id':o['id']});result['recovered_cm3']=recovered
    elif k=='program_object':
        code=workcode.validate_device(q.get('code'));count=sum('tick' in x['state'].get('device',{}).get('code',{}) for x in h['objects']+h.get('outdoor_objects',[])+h.get('carried_objects',[]) if x['id']!=o['id'])
        if 'tick' in code and count>=8:raise ValueError('Eight automatic devices maximum')
        st['device']={'code':code,'variables':{},'display':{},'tones':[],'paused':False};result['programmed']=True
    elif k=='press_object':
        d=st.get('device')
        if not d or d.get('paused'):raise ValueError('Active device required')
        d['indoors']=bool(room);result.update(workcode.execute(d,s,a['site'],'press'))
    elif k=='pause_object':
        if not st.get('device') or type(q.get('paused')) is not bool:raise ValueError('Specify device and paused boolean')
        st['device']['paused']=q['paused'];result['paused']=q['paused']
    elif k=='share_object':
        if type(q.get('shared')) is not bool:raise ValueError('Specify shared boolean')
        st.update(shared=q['shared'],parts=parts);result['shared']=q['shared']
    else:raise ValueError('Unknown workshop action')
    commit(db,s,h,k,o['id']);return result
