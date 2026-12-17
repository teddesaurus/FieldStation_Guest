"""Versioned, fictional local metric geography; no external map services.
Hydrology remains the equal-area five-store model. Terrain does not add water.
"""
import math
import heapq
from collections import Counter
from ecology import HABITATS
from spatial import PATCHES, micro_weather

MAP_VERSION = 3
CELL = 160  # metres; equal area habitat footprints
# Local x east, y north; coordinates are not Earth locations.
ORIGINS = {'woodland': (0,320), 'meadow': (160,320), 'garden': (320,320),
           'wetland': (160,160), 'pond': (160,0)}
WET = {'wetland:shallow_pool','pond:shallows','pond:open_water','pond:deep_water'}
# A south-draining valley, with a low pond basin and a rise west of the meadow.
def elevation(x,y):
    return 100 + .095*y + 12*math.exp(-((x-70)**2+(y-425)**2)/8500) - 5*math.exp(-((x-240)**2+(y-65)**2)/5000) + 2*math.sin(x/55)*math.sin(y/70)

SITES = {}
for h,(x,y) in ORIGINS.items():
    for p,(dx,dy) in zip(PATCHES[h], ((40,120),(120,120),(40,40),(120,40))):
        key=h+':'+p
        SITES[key] = dict(id=key,habitat=h,patch=p,x=x+dx,y=y+dy,walkable=key not in WET)
# Move the shore north of the pond's other sites; wetland edge stays on its east bank.
SITES['pond:shore'].update(x=240,y=150)
SITES['pond:shallows'].update(x=205,y=100)
SITES['pond:open_water'].update(x=275,y=90)
SITES['pond:deep_water'].update(x=240,y=40)
SITES['wetland:edge'].update(x=300,y=220)
SITES['home:cottage'] = dict(id='home:cottage',habitat='woodland',patch='edge',x=145,y=346,walkable=True,structure='cottage')
SITES['home:workshop'] = dict(id='home:workshop',habitat='meadow',patch='hollow',x=175,y=346,walkable=True,structure='workshop')
SITES['home:greenhouse'] = dict(id='home:greenhouse',habitat='garden',patch='bed_a',x=364,y=431,walkable=True,structure='greenhouse')
SITES['home:shed'] = dict(id='home:shed',habitat='garden',patch='bed_a',x=378,y=420,walkable=True,structure='shed')
for s in SITES.values():
    s['z']=round(elevation(s['x'],s['y']),2)

# Explicit trail network. Paths follow land or a defined raised boardwalk.
PAIRS = [
 ('woodland:canopy','woodland:glade'),('woodland:canopy','woodland:deadwood'),('woodland:deadwood','woodland:edge'),('woodland:glade','woodland:edge'),
 ('meadow:dry_rise','meadow:flower_bank'),('meadow:dry_rise','meadow:hollow'),('meadow:hollow','meadow:edge'),('meadow:flower_bank','meadow:edge'),
 ('garden:bed_a','garden:bed_b'),('garden:bed_a','garden:compost'),('garden:compost','garden:edge'),('garden:bed_b','garden:edge'),
 ('woodland:glade','meadow:dry_rise'),('woodland:edge','meadow:hollow'),('meadow:flower_bank','garden:bed_a'),('meadow:edge','garden:compost'),
 ('meadow:hollow','wetland:sedge_bank'),('meadow:edge','wetland:mudflat'),('wetland:sedge_bank','wetland:mudflat'),('wetland:mudflat','wetland:edge'),('wetland:edge','pond:shore'), ('woodland:edge','home:cottage'),('home:cottage','home:workshop'),('home:workshop','meadow:hollow'),('garden:bed_a','home:greenhouse'),('home:greenhouse','home:shed'),('home:shed','garden:bed_b')]


def segment(a,b):
    dx=b['x']-a['x']; dy=b['y']-a['y']; horizontal=math.hypot(dx,dy)
    steps=max(1,math.ceil(horizontal/5)); distance=ascent=descent=seconds=0.
    last=elevation(a['x'],a['y'])
    for i in range(1,steps+1):
        z=elevation(a['x']+dx*i/steps,a['y']+dy*i/steps); dz=z-last; last=z
        d=horizontal/steps; grade=dz/d; distance+=math.hypot(d,dz)
        ascent+=max(0,dz); descent+=max(0,-dz)
        # Tobler-like walking speed, illustrative, bounded away from zero.
        speed=max(.3,6*math.exp(-3.5*abs(grade+.05)))/3.6
        seconds+=d/speed
    boardwalk=any(v['habitat']=='wetland' for v in (a,b)) or b['habitat']=='pond' or a['habitat']=='pond'
    return dict(start=a['id'],end=b['id'],distance_m=round(distance,2),ascent_m=round(ascent,2),descent_m=round(descent,2),minutes=round(seconds/60*(1.15 if boardwalk else 1),3),surface='raised path' if boardwalk else 'trail')

GRAPH={k:[] for k,v in SITES.items() if v['walkable']}
for a,b in PAIRS:
    GRAPH[a].append(segment(SITES[a],SITES[b])); GRAPH[b].append(segment(SITES[b],SITES[a]))


def route(start,end):
    if start not in GRAPH or end not in GRAPH: raise ValueError('Select two accessible trail sites.')
    queue=[(0.,0,start,[])]; best={}; serial=0
    while queue:
        t,_,k,legs=heapq.heappop(queue)
        if k in best: continue
        best[k]=t
        if k==end:
            return dict(sites=[start]+[x['end'] for x in legs],legs=legs,minutes=round(t,2),distance_m=round(sum(x['distance_m'] for x in legs),2),ascent_m=round(sum(x['ascent_m'] for x in legs),2),descent_m=round(sum(x['descent_m'] for x in legs),2))
        for e in GRAPH[k]:
            if e['end'] not in best:
                serial+=1; heapq.heappush(queue,(t+e['minutes'],serial,e['end'],legs+[e]))
    raise ValueError('No connecting trail.')


def terrain_clear(a,b):
    d=math.hypot(b['x']-a['x'],b['y']-a['y']); steps=max(1,math.ceil(d/5))
    z1=elevation(a['x'],a['y'])+1.6; z2=elevation(b['x'],b['y'])+1.0
    return all(elevation(a['x']+(b['x']-a['x'])*i/steps,a['y']+(b['y']-a['y'])*i/steps) <= z1+(z2-z1)*i/steps for i in range(1,steps))


def observe(state,site):
    """Read-only survey from a trail node, not a moving agent or exact sensor.
    Only conspicuous local organisms and nearby singing birds; no hidden state.
    """
    if site not in GRAPH: raise ValueError('Observation requires an accessible trail site.')
    loc=SITES[site]; h=loc['habitat']; p=loc['patch']; v=state['habitats'][h]
    weather={h:dict(water=v['water']/HABITATS[h][0],light=v['light'],temperature=v['temperature'])}
    micro=micro_weather(weather,h,p)
    sun=state['environment']['sky']['sun']['altitude']; raining=state['rain_mm']>0
    radius=130 if sun>0 else 25
    if raining: radius*=.65
    if h=='woodland': radius*=1-.5*state['environment']['canopy']
    visible=[]
    for k,b in SITES.items():
        d=math.hypot(b['x']-loc['x'],b['y']-loc['y'])
        if d<=radius and terrain_clear(loc,b): visible.append(k)
    counts=Counter(o['species'] for o in state['biosphere']['organisms'] if o['habitat']==h and o['patch']==p and o['guild'] in ('plant','bird') and o['stage'] not in ('nestling','juvenile') and sun>0)
    heard=[]
    for bird in state['biosphere']['bird_sightings']:
        b=SITES[bird['habitat']+':'+bird['patch']]
        d=math.hypot(b['x']-loc['x'],b['y']-loc['y'])
        if bird['activity']=='singing' and d<= (90 if raining else 150): heard.append(dict(species=bird['species'],distance_m=round(d),bearing_deg=round(math.degrees(math.atan2(b['x']-loc['x'],b['y']-loc['y']))%360)))
    return dict(tick=state['tick'],site=site,elevation_m=loc['z'],temperature_c=round(micro['temperature'],1),light='dark' if sun<=0 else 'dim' if micro['light']<.25 else 'bright',ground='dry' if micro['water']<.35 else 'damp' if micro['water']<.7 else 'wet',rain=raining,visible_sites=visible,conspicuous_local_species=dict(counts),heard=heard,visibility_radius_m=round(radius),note='Patch-level proxy observations; no individual coordinates or guaranteed detections.')


def map_data():
    grid=[]
    for y in range(0,480,CELL//16):
        for x in range(0,480,CELL//16):
            if any(ox<=x<ox+CELL and oy<=y<oy+CELL for ox,oy in ORIGINS.values()):
                grid.append([x,y,round(elevation(x+5,y+5),1)])
    # Marching squares: contour line segments on the sampled terrain; saddle cells split in fixed order.
    contours=[]
    for h,(ox,oy) in ORIGINS.items():
        for y in range(oy,oy+CELL,10):
            for x in range(ox,ox+CELL,10):
                corners=[(x,y),(x+10,y),(x+10,y+10),(x,y+10)]
                z=[elevation(*p) for p in corners]
                for level in range(95,170,5):
                    points=[]
                    for i,j in ((0,1),(1,2),(2,3),(3,0)):
                        if (z[i]<level<=z[j]) or (z[j]<level<=z[i]):
                            f=(level-z[i])/(z[j]-z[i]); points.append([round(corners[i][k]+f*(corners[j][k]-corners[i][k]),2) for k in (0,1)])
                    for i in range(0,len(points)-1,2): contours.append([level,*points[i],*points[i+1]])
    return dict(version=MAP_VERSION,cell_m=CELL,bounds_m=[0,0,480,480],habitats=ORIGINS,sites=list(SITES.values()),trails=[segment(SITES[a],SITES[b]) for a,b in PAIRS],grid=grid,contours=contours,contour_interval_m=5,drainage=[['woodland','wetland'],['meadow','wetland'],['garden','wetland'],['wetland','pond']])
