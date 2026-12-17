"""Bounded creative media. No execution of arbitrary source, network or host access."""
import io, json, math, re, sqlite3, wave, struct
from array import array
from html import escape
from copy import deepcopy
from home import STRUCTURES

COLOR=re.compile(r'#[0-9a-fA-F]{6}\Z')
KINDS=('writing','drawing','music','object')
RATE=16000

def num(v,lo,hi):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi: raise ValueError('Number outside permitted range')
    return v

def integer(v,lo,hi):
    if type(v)!=int: raise ValueError('Integer required')
    return num(v,lo,hi)

def string(v,limit):
    if not isinstance(v,str) or len(v)>limit: raise ValueError('Invalid text length')
    return v

def color(v):
    if not isinstance(v,str) or not COLOR.fullmatch(v): raise ValueError('Use six-digit hex colors')
    return v.lower()

def vector(v,n,lo,hi):
    if not isinstance(v,list) or len(v)!=n: raise ValueError('Invalid coordinate vector')
    return [num(x,lo,hi) for x in v]

def rows(v,limit):
    if not isinstance(v,list) or len(v)>limit or not all(isinstance(x,dict) for x in v): raise ValueError('Invalid element list')
    return v

def validate(kind,data):
    if not isinstance(data,dict): raise ValueError('Project data must be an object')
    if kind=='writing': return {'text':string(data.get('text',''),24000)}
    if kind=='music':
        bpm=integer(data.get('bpm',90),40,240); notes=[]; end=0
        for n in rows(data.get('notes',[]),256):
            start=num(n.get('start'),0,240); dur=num(n.get('duration'),.125,16)
            pitch=integer(n.get('pitch'),36,96); voice=n.get('voice','soft')
            if voice not in ('soft','pluck','bell'): raise ValueError('Unknown instrument')
            notes.append(dict(start=start,duration=dur,pitch=pitch,voice=voice,volume=num(n.get('volume',.6),0,1)));end=max(end,start+dur)
        if end*60/bpm>60: raise ValueError('Maximum duration is 60 seconds')
        if sum(math.ceil(n['duration']*60/bpm*RATE) for n in notes)>RATE*180:raise ValueError('Composition exceeds render budget')
        return dict(bpm=bpm,notes=notes)
    if kind=='drawing':
        shapes=[]
        for s in rows(data.get('shapes',[]),400):
            t=s.get('type'); c=color(s.get('color')); q=dict(type=t,color=c)
            if t=='ellipse':q.update(center=vector(s.get('center'),2,0,1000),radii=vector(s.get('radii'),2,.1,1000))
            elif t=='rect':q.update(at=vector(s.get('at'),2,0,1000),size=vector(s.get('size'),2,.1,1000))
            elif t in ('line','polygon'):
                p=s.get('points');
                if not isinstance(p,list) or not (2 if t=='line' else 3)<=len(p)<=100:raise ValueError('Invalid point count')
                q['points']=[vector(x,2,0,1000) for x in p]
                if t=='line':q['width']=num(s.get('width',3),.1,40)
            else:raise ValueError('Unknown drawing primitive')
            shapes.append(q)
        return dict(background=color(data.get('background','#f5efe2')),shapes=shapes)
    if kind=='object':
        parts=[]
        from workshop import expand
        expanded,_=expand(data)
        if "program" in data:
            from workcode import geometry
            expanded+=geometry(data["program"])
        if len(expanded)>64:raise ValueError("Too many parts")
        for p in expanded:
            at=vector(p.get('at'),3,0,4);size=vector(p.get('size'),3,.01,4)
            if any(a+b>4 for a,b in zip(at,size)):raise ValueError('Design must fit a 4 m cube')
            parts.append(dict(at=at,size=size,color=color(p.get('color','#ae8b61'))))
        return dict(parts=parts,description=string(data.get('description',''),1000),**({'source_program':data['program']} if 'program' in data else {}))
    raise ValueError('Unknown project kind')

def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS creative_projects (id INTEGER PRIMARY KEY AUTOINCREMENT, revision INTEGER NOT NULL, tick INTEGER NOT NULL, title TEXT NOT NULL, kind TEXT NOT NULL, visibility TEXT NOT NULL, data TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS creative_versions (id INTEGER NOT NULL, revision INTEGER NOT NULL, tick INTEGER NOT NULL, title TEXT NOT NULL, kind TEXT NOT NULL, visibility TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY(id,revision))')

def record(row):
    if not row:raise ValueError('Unknown project')
    id,revision,tick,title,kind,visibility,data=row
    return dict(id=id,revision=revision,tick=tick,title=title,kind=kind,visibility=visibility,data=json.loads(data))

def get(db,id,revision=None):
    integer(id,1,2**53-1)
    return record(db.execute('SELECT * FROM creative_projects WHERE id=?',(id,)).fetchone() if revision is None else db.execute('SELECT * FROM creative_versions WHERE id=? AND revision=?',(id,revision)).fetchone())

def list_projects(db,shared=False):
    return [record(r) for r in db.execute('SELECT * FROM creative_projects'+(" WHERE visibility='shared'" if shared else '')+' ORDER BY id DESC LIMIT 200')]

def versions(db,id):
    get(db,id)
    return [record(r) for r in db.execute('SELECT * FROM creative_versions WHERE id=? ORDER BY revision DESC LIMIT 200',(id,))]

def save(db,tick,req):
    if not isinstance(req,dict):raise ValueError('Project object required')
    title=string(req.get('title'),120).strip();kind=req.get('kind');vis=req.get('visibility','private')
    if not title or kind not in KINDS or vis not in ('private','shared'):raise ValueError('Invalid project metadata')
    data=validate(kind,req.get('data')); raw=json.dumps(data,ensure_ascii=False,allow_nan=False)
    if len(raw.encode())>200000:raise ValueError('Project is too large')
    id=req.get('id')
    if id is None:
        if db.execute('SELECT count(*) FROM creative_projects').fetchone()[0]>=200:raise ValueError('Project limit reached')
        rev=1; id=db.execute('INSERT INTO creative_projects(revision,tick,title,kind,visibility,data) VALUES(?,?,?,?,?,?)',(rev,tick,title,kind,vis,raw)).lastrowid
    else:
        old=get(db,id)
        if req.get('revision')!=old['revision'] or kind!=old['kind']:raise ValueError('Stale revision or changed project type')
        rev=old['revision']+1
        if rev>200:raise ValueError('Revision limit reached')
        db.execute('UPDATE creative_projects SET revision=?,tick=?,title=?,kind=?,visibility=?,data=? WHERE id=?',(rev,tick,title,kind,vis,raw,id))
    db.execute('INSERT INTO creative_versions VALUES(?,?,?,?,?,?,?)',(id,rev,tick,title,kind,vis,raw))
    return get(db,id)

def svg(data):
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000"><rect width="1000" height="1000" fill="{data["background"]}"/>']
    for s in data['shapes']:
        c=s['color'];t=s['type']
        if t=='ellipse':x,y=s['center'];a,b=s['radii'];out.append(f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" fill="{c}"/>')
        elif t=='rect':x,y=s['at'];a,b=s['size'];out.append(f'<rect x="{x}" y="{y}" width="{a}" height="{b}" fill="{c}"/>')
        else:
            points=' '.join(f'{x},{y}' for x,y in s['points'])
            out.append(f'<polygon points="{points}" fill="{c}"/>' if t=='polygon' else f'<polyline points="{points}" fill="none" stroke="{c}" stroke-width="{s["width"]}" stroke-linecap="round" stroke-linejoin="round"/>')
    return (''.join(out)+'</svg>').encode()

def wav(data):
    notes=data['notes'];unit=60/data['bpm'];end=max((n['start']+n['duration'] for n in notes),default=.25)
    mix=array('f',[0])*max(1,math.ceil(end*unit*RATE))
    # Budget total rendered note-samples, even for overlapping notes.
    if sum(math.ceil(n['duration']*unit*RATE) for n in notes)>RATE*180:raise ValueError('Composition exceeds render budget')
    for n in notes:
        f=440*2**((n['pitch']-69)/12); start=int(n['start']*unit*RATE);length=min(len(mix)-start,math.ceil(n['duration']*unit*RATE)); voice=n['voice']
        for i in range(length):
            t=i/RATE; phase=2*math.pi*f*t;env=min(1,i/160,(length-i)/320)
            if voice=='soft':v=.85*math.sin(phase)+.15*math.sin(phase*2)
            elif voice=='pluck':v=(.7*math.sin(phase)+.3*math.sin(phase*2))*math.exp(-3*t)
            else:v=(.7*math.sin(phase)+.3*math.sin(phase*2.76))*math.exp(-2*t)
            mix[start+i]+=v*env*n['volume']*.24
    peak=max(1,max(map(abs,mix))); pcm=array('h',(int(max(-1,min(1,v/peak))*32767) for v in mix))
    import sys
    if sys.byteorder!='little':pcm.byteswap()
    buf=io.BytesIO()
    with wave.open(buf,'wb') as w:w.setparams((1,2,RATE,0,'NONE','not compressed'));w.writeframes(pcm.tobytes())
    return buf.getvalue()

def obj(data):
    # x,y,z in metres; z is up. Each independent part is a cuboid.
    out=['# FieldStation object design; metres; z up'];k=1
    for i,p in enumerate(data['parts']):
        x,y,z=p['at'];a,b,c=p['size'];out.append(f'o part_{i+1}')
        out.extend(f'v {X} {Y} {Z}' for X,Y,Z in [(x,y,z),(x+a,y,z),(x+a,y+b,z),(x,y+b,z),(x,y,z+c),(x+a,y,z+c),(x+a,y+b,z+c),(x,y+b,z+c)])
        for face in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):out.append('f '+' '.join(str(k+j) for j in face))
        k+=8
    return ('\n'.join(out)+'\n').encode()

def artifact(p):
    kind=p['kind'];data=p['data']
    if kind=='drawing':return svg(data),'image/svg+xml','svg'
    if kind=='music':return wav(data),'audio/wav','wav'
    if kind=='object':return obj(data),'text/plain; charset=utf-8','obj'
    return data['text'].encode(),'text/plain; charset=utf-8','txt'

def place(state,p,req):
    if p['kind']!='object' or not p['data']['parts']:raise ValueError('Nonempty object design required')
    out=dict(state);h=deepcopy(state['home']);out['home']=h;d=h['domestic']
    if req.get('domestic_revision')!=d['revision']:raise ValueError('Stale domestic revision')
    if len(h['objects'])>=1000:raise ValueError('Object capacity reached')
    from domestic import _room
    building=req.get('structure');zone=req.get('zone')
    if building not in STRUCTURES or zone not in STRUCTURES[building]['zones']:raise ValueError('Unknown destination')
    room=_room(building,zone);level='attic' if room=='attic' else 'ground';rect=next(r['rect'] for r in STRUCTURES[building]['levels'][level] if r['id']==room)
    pos=vector(req.get('position',STRUCTURES[building]['zones'][zone]),2,0,8)
    width,depth,height=[max(q['at'][i]+q['size'][i] for q in p['data']['parts']) for i in range(3)]
    if not (rect[0]<=pos[0] and rect[1]<=pos[1] and pos[0]+width<=rect[0]+rect[2] and pos[1]+depth<=rect[1]+rect[3] and height<=2.5):raise ValueError('Design exceeds destination bounds')
    d['revision']+=1;oid=f'creative-{p["id"]}-{d["revision"]}'
    h['objects'].append(dict(id=oid,name=p['title'],structure=building,room=room,zone=zone,movable=True,affordance='custom object',position=pos,rotation=0,state={'design_id':p['id'],'design_revision':p['revision'],'dimensions_m':[width,depth,height],'color':p['data']['parts'][0]['color']}))
    d['last_action']=dict(tick=state['tick'],action='create_object',revision=d['revision']);return out,oid
