"""Continuous metric observer coordinates. Ecology remains patch-based."""
import math
from geography import ORIGINS,CELL,SITES,GRAPH,elevation,observe,route

def coordinate(x,y):
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (x,y)):raise ValueError('Finite metric coordinates required')
    for h,(ox,oy) in ORIGINS.items():
        if ox<=x<ox+CELL and oy<=y<oy+CELL:return h
    raise ValueError('Outside property')

def locate(x,y,walkable=False):
    h=coordinate(x,y)
    sites=[v for v in SITES.values() if v['habitat']==h and not v.get('structure')]
    loc=min(sites,key=lambda v:math.hypot(x-v['x'],y-v['y']))
    if walkable and (not loc['walkable'] or h=='pond' and y<135):raise ValueError('Water is not walkable')
    return loc

def survey(s,x,y):
    loc=locate(x,y); nearest=min((v for v in SITES.values() if v['walkable'] and v['habitat']==loc['habitat']),key=lambda v:math.hypot(x-v['x'],y-v['y']))
    result=observe(s,nearest['id']);result.update(x=round(x,2),y=round(y,2),elevation_m=round(elevation(x,y),2),patch=loc['patch'],habitat=loc['habitat'],walkable=loc['walkable'],proxy_site=nearest['id'])
    if loc['id']!=nearest['id']:
        result['conspicuous_local_species']={};result['heard']=[]
    b=s['biosphere']; counts={}
    for o in b['organisms']:
        if o['habitat']==loc['habitat'] and o['patch']==loc['patch'] and o['stage']=='adult':counts[o['species']]=counts.get(o['species'],0)+1
    result['sound']={'frogs':counts.get('frog',0) if s['minute']>=1020 or s['minute']<420 else 0,'insects':sum(counts.get(k,0) for k in ('bumblebee','grasshopper','dragonfly')) if result['temperature_c']>12 and result['light']!='dark' else 0,'rain':s['rain_mm'],'water_flow':sum(v for k,v in (s.get('water_budget') or {}).get('transfers',{}).items() if loc['habitat'] in k.split('_'))}
    result['note']='Continuous terrain position; survey and sound inputs are patch proxies, not precise individual coordinates. Wind is not yet modeled.'
    return result

def walk_plan(a,x,y,tick):
    # Validate the actual stored coordinate, not an unrounded point that might
    # round across a property or water boundary.
    coordinate(x,y);x,y=round(x,2),round(y,2)
    dest=locate(x,y,True);start=a.get('position_m') or [SITES[a['site']]['x'],SITES[a['site']]['y']];sx,sy=start
    d=math.hypot(x-sx,y-sy); n=max(1,math.ceil(d/3))
    # Straight line across accessible land, no implicit crossing of gaps or water.
    for i in range(n+1):locate(sx+(x-sx)*i/n,sy+(y-sy)*i/n,True)
    if d<.1:raise ValueError('Already here')
    return {'destination':dest['id'],'position_m':[round(x,2),round(y,2)],'route':[a['site'],dest['id']],'depart_tick':tick,'arrive_tick':tick+max(1,math.ceil(d/60/15)),'distance_m':round(d,2)}
