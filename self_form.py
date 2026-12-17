"""Resident-authored, versioned visual embodiment. No physical or host effects."""
import math, re, copy

ACTIONS={'form_open','form_save','form_restore','form_perform','form_stop'}
DEFAULT={'revision':0,'width':1.0,'height':1.0,'motions':{}}
NEUTRAL={'idle','standing','resting'}

def number(v,lo,hi):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:
        raise ValueError('Visual parameter out of bounds')
    return float(v)

def current(a):
    return a.get('form_versions',[DEFAULT])[-1]

def action(a,req,tick):
    k=req['action']; versions=a.get('form_versions',[DEFAULT]); old=versions[-1]
    if k=='form_open':
        rev=req.get('form_revision',old['revision'])
        if type(rev)!=int:raise ValueError('Invalid form revision')
        row=next((v for v in versions if v['revision']==rev),None)
        if row is None:raise ValueError('Unknown form revision')
        return {'form':copy.deepcopy(row),'revisions':[v['revision'] for v in versions]}
    if k=='form_stop':
        a.pop('form_cue',None);return {'status':'stopped'}
    if k=='form_perform':
        name=req.get('motion')
        if not isinstance(name,str) or name not in old['motions']:raise ValueError('Unknown motion')
        if a['site']!='home:cottage' or a['room'] not in ('studio','attic') or a['activity'] not in NEUTRAL or a['travel']:
            raise ValueError('Use a neutral cottage pose for this visual prototype')
        a['form_cue']={'id':a['revision']+1,'tick':tick,'motion':name,'revision':old['revision'],'room':a['room']}
        return {'status':'visual cue recorded','motion':name}
    if type(req.get('form_revision'))!=int or req['form_revision']!=old['revision']:
        raise ValueError('Stale form revision')
    if len(versions)>=128:raise ValueError('Form history limit reached; request archival support')
    if k=='form_restore':
        rev=req.get('restore_revision')
        if type(rev)!=int:raise ValueError('Invalid restore revision')
        found=next((v for v in versions if v['revision']==rev),None)
        if found is None:raise ValueError('Unknown form revision')
        new=copy.deepcopy(found)
    elif k=='form_save':
        data=req.get('form')
        if not isinstance(data,dict) or set(data)-{'width','height','motions'}:raise ValueError('Expected visual form fields')
        new={'width':number(data.get('width',1),.7,1.3),'height':number(data.get('height',1),.7,1.3),'motions':{}}
        motions=data.get('motions',{})
        if not isinstance(motions,dict) or len(motions)>8:raise ValueError('At most eight motions per revision')
        for name,frames in motions.items():
            if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,39}',name) or not isinstance(frames,list) or not 2<=len(frames)<=12:raise ValueError('Invalid motion')
            out=[]
            for f in frames:
                if not isinstance(f,dict) or set(f)-{'t','angle','lift','stretch'}:raise ValueError('Invalid keyframe')
                out.append({'t':number(f.get('t'),0,4),'angle':number(f.get('angle',0),-25,25),'lift':number(f.get('lift',0),0,.18),'stretch':number(f.get('stretch',1),.8,1.2)})
            if out[0]['t']!=0 or any(b['t']<=a_['t'] for a_,b in zip(out,out[1:])) or out[-1]['t']<.2:raise ValueError('Increasing keyframe times from zero required')
            for f in (out[0],out[-1]):
                if (f['angle'],f['lift'],f['stretch'])!=(0,0,1):raise ValueError('Start and end in neutral pose')
            new['motions'][name]=out
    else:raise ValueError('Unknown form action')
    new['revision']=old['revision']+1
    a['form_versions']=[*versions,new];a.pop('form_cue',None)
    return {'form':copy.deepcopy(new)}

def projection(a,tick):
    """Local visual data only; no private draft/history in the view."""
    form=current(a); out={'width':form['width'],'height':form['height']}
    cue=a.get('form_cue')
    if cue and cue['tick']==tick and cue['room']==a['room'] and cue['revision']==form['revision'] and a['activity'] in NEUTRAL:
        out['cue']={'id':cue['id'],'frames':form['motions'][cue['motion']]}
    return out
