"""Domestic affordances: deterministic, simulated only. No actor or real purchases."""
from copy import deepcopy
import math
import re
from home import STRUCTURES

# Default delivery target in grams, storage, illustrative shelf life in world days.
GROCERIES = {
 'flour':(1000,'pantry',90),'rice':(1000,'pantry',180),'oats':(500,'pantry',90),
 'dried beans':(750,'pantry',180),'salt':(250,'pantry',365),'sugar':(500,'pantry',365),
 'cooking oil':(500,'pantry',90),'tea':(100,'pantry',180),'coffee':(250,'pantry',90),'dried herbs':(30,'pantry',180),
 'bread':(400,'pantry',4),'apples':(500,'chilled',14),'carrots':(400,'chilled',14),
 'leafy greens':(250,'chilled',5),'tomatoes':(350,'chilled',7),'potatoes':(600,'pantry',21),
 'onions':(300,'pantry',21),'milk':(500,'chilled',6),'eggs':(300,'chilled',14),
 'butter':(150,'chilled',21),'cheese':(200,'chilled',14),'yogurt':(250,'chilled',7),
 'tofu':(300,'chilled',7),'lentils':(400,'pantry',180),'frozen berries':(300,'frozen',90),
 'mushrooms':(200,'chilled',5),'fresh herbs':(50,'chilled',5),'pasta':(400,'pantry',180),
 'lemons':(200,'chilled',14),'peanut butter':(250,'pantry',90),'olive oil':(250,'pantry',90),
 'chicken':(0,'chilled',3),'fish':(0,'chilled',2),'chocolate':(0,'pantry',90),
 'spices':(0,'pantry',180),'cream':(0,'chilled',5),'oranges':(0,'chilled',14)}
STORAGE_RATE={'pantry':1.,'chilled':1.,'frozen':.04}
CAPACITY={'pantry':30000,'chilled':12000,'frozen':8000} # mass proxies, not volumes
PALETTE=re.compile(r'^#[0-9a-fA-F]{6}$')

def _object(id,name,affordance,state):
    return dict(id=id,name=name,structure='cottage',room='studio',zone='kitchen',movable=False,affordance=affordance,state=state)

def _lot(d,name,grams,storage,life,tick):
    d['next_lot']+=1
    d['lots'].append(dict(id=f"food-{d['next_lot']}",name=name,grams=grams,storage=storage,life_days=life,age_days=0.,received_tick=tick))

def _used(d,storage): return sum(l['grams'] for l in d['lots'] if l['storage']==storage)

def _delivery(d,tick):
    received={}
    for name,target in d['order'].items():
        _,storage,life=GROCERIES[name]
        stock=sum(l['grams'] for l in d['lots'] if l['name']==name)
        amount=min(max(0,target-stock),max(0,CAPACITY[storage]-_used(d,storage)))
        if amount:
            _lot(d,name,amount,storage,life,tick);received[name]=amount
    d['last_delivery']={'tick':tick,'received_grams':received}
    d['deliveries']+=1

def _position(o):
    s=STRUCTURES[o['structure']]; x,y=s['zones'][o['zone']]
    # zone anchors are not collision-resolved furniture layouts.
    anchors={'reading-soft-armchair':[2.7,1.25],'reading-side-table':[3.45,.8],'reading-reading-lamp':[3.25,.55],'bed-bed':[4.85,1.3],'bed-bedside-table':[5.65,.75],'bed-bedside-lamp':[5.65,.75],'hearth-fireplace':[.9,.65],'hearth-living-room-rug':[1.9,2.2],'dining-dining-table':[3.7,4.45],'desk-writing-desk':[5.1,2.9],'kitchen-stove':[.5,4.2],'kitchen-sink':[.5,5.15],'bath-deep-bathtub':[6.6,1.1]}
    return anchors.get(o['id'],[x,y])

# Starter layout only; never overwrite a cottage with recorded domestic actions.
PREVIOUS_HOME_LAYOUT={
 'hearth-fireplace':[3.05,.35],'hearth-firewood-basket':[3.65,.95],'hearth-living-room-rug':[3.35,2.3],
 'reading-soft-armchair':[3.95,1.7],'reading-side-table':[4.7,1.35],'reading-reading-lamp':[4.7,1.35],
 'reading-bookshelf-1':[4.25,.35],'reading-bookshelf-2':[4.95,.35],'reading-bookshelf-3':[5.65,.35],
 'bed-bed':[5.3,2.5],'bed-bedside-table':[5.65,1.35],'bed-bedside-lamp':[5.65,1.35],'bed-clothing-chest':[5.5,3.7],
 'desk-writing-desk':[1.1,4.1],'desk-desk-chair':[1.2,4.95],
 'kitchen-stove':[1.85,1.05],'kitchen-sink':[.95,1.05],'kitchen-cupboard-1':[.35,.55],'kitchen-cupboard-2':[2.35,.55],
 'kitchen-worktop':[.55,1.7],'kitchen-overhead-light':[1.2,1.2],'dom-refrigerator':[.35,2.75],'dom-freezer':[.35,3.65],
 'dining-dining-table':[3.2,4.4],'dining-dining-chair-1':[2.3,4.25],'dining-dining-chair-2':[4.1,4.25],
 'dining-dining-chair-3':[3.2,3.75],'dining-dining-chair-4':[3.2,5.1],
 'entry-doormat':[3.0,6.65],'entry-entry-bench':[5.3,5.65],'entry-entry-light':[3,6.15],'v08-entry-storage-trunk':[5.5,6.55]}

HOME_LAYOUT={
 'hearth-fireplace':[3.05,.25],'hearth-firewood-basket':[2.55,1.0],'hearth-living-room-rug':[3.50,2.3],
 'reading-soft-armchair':[3.75,1.8],'reading-side-table':[4.35,1.35],'reading-reading-lamp':[4.35,1.35],
 'reading-bookshelf-1':[4.15,.30],'reading-bookshelf-2':[4.80,.30],'reading-bookshelf-3':[5.45,.30],
 'bed-bed':[5.15,2.65],'bed-bedside-table':[5.80,1.70],'bed-bedside-lamp':[5.80,1.70],'bed-clothing-chest':[5.35,4.15],
 'desk-writing-desk':[.85,3.85],'desk-desk-chair':[.90,4.95],
 'kitchen-stove':[1.85,.65],'kitchen-sink':[1.15,.65],'kitchen-cupboard-1':[.40,.65],'kitchen-cupboard-2':[2.48,.65],
 'kitchen-worktop':[.40,1.85],'kitchen-overhead-light':[1.2,1.2],'dom-refrigerator':[.40,2.60],'dom-freezer':[.40,3.20],
 'dining-dining-table':[3.05,4.65],'dining-dining-chair-1':[1.95,4.70],'dining-dining-chair-2':[4.15,4.70],
 'dining-dining-chair-3':[3.05,3.55],'dining-dining-chair-4':[3.05,5.95],
 'entry-doormat':[3.0,6.75],'entry-entry-bench':[5.15,5.75],'entry-entry-light':[3,6.15],'v08-entry-storage-trunk':[5.50,6.65]}
HOME_ROTATIONS={'dining-dining-chair-1':90,'dining-dining-chair-2':270,'dining-dining-chair-3':180,'desk-desk-chair':180}

ILLUSTRATED_LAYOUT={**HOME_LAYOUT,
 'hearth-fireplace':[3.0,.10],'hearth-firewood-basket':[2.35,1.45],
 'hearth-living-room-rug':[3.50,2.65],
 'reading-bookshelf-1':[3.82,.35],'reading-bookshelf-2':[5.65,.35],'reading-bookshelf-3':[.20,.20],
 'reading-soft-armchair':[3.85,2.15],'reading-side-table':[4.55,2.0],'reading-reading-lamp':[4.55,2.0],
 'bed-bed':[5.22,2.95],'bed-bedside-table':[5.76,2.23],'bed-bedside-lamp':[5.76,2.23],'bed-clothing-chest':[5.25,4.25],
 'desk-writing-desk':[1.15,3.95],'desk-desk-chair':[1.13,4.95],
 'kitchen-cupboard-1':[.40,.65],'kitchen-sink':[1.15,.65],'kitchen-stove':[1.88,.65],'kitchen-cupboard-2':[2.53,.65],
 'kitchen-worktop':[.60,1.78],'dom-refrigerator':[.25,2.25],'dom-freezer':[.85,2.42],
 'dining-dining-table':[3.12,4.80],'dining-dining-chair-1':[2.10,4.80],'dining-dining-chair-2':[4.17,4.80],
 'dining-dining-chair-3':[3.12,3.72],'dining-dining-chair-4':[3.12,5.98],
 'entry-entry-bench':[5.15,5.55],'v08-entry-storage-trunk':[5.55,6.55]}

# v4: reserve the central fireplace frontage and leave open paths between zones.
# The footprint, individual inventory and resident actions are unchanged.
COHERENT_LAYOUT={**ILLUSTRATED_LAYOUT,
 'hearth-firewood-basket':[2.16,1.10], 'hearth-living-room-rug':[4.05,2.55],
 'reading-bookshelf-1':[4.00,.12], 'reading-bookshelf-2':[5.85,.12], 'reading-bookshelf-3':[.12,.12],
 'reading-soft-armchair':[4.00,1.95], 'reading-side-table':[4.72,1.75], 'reading-reading-lamp':[4.72,1.75],
 'bed-bed':[5.26,3.2], 'bed-bedside-table':[5.85,2.15], 'bed-bedside-lamp':[5.85,2.15],
 'kitchen-cupboard-1':[.65,.55], 'kitchen-sink':[1.32,.55], 'kitchen-stove':[1.99,.55],
 'kitchen-cupboard-2':[.40,1.75], 'kitchen-worktop':[1.20,1.75],
 'dom-refrigerator':[.23,2.85], 'dom-freezer':[.88,2.85],
 'desk-writing-desk':[1.12,4.16], 'desk-desk-chair':[1.12,5.25],
 'dining-dining-table':[3.13,4.70], 'dining-dining-chair-1':[2.12,4.70],
 'dining-dining-chair-2':[4.18,4.70], 'dining-dining-chair-3':[3.13,3.72], 'dining-dining-chair-4':[3.13,5.90],
 'entry-entry-bench':[5.10,5.65], 'v08-entry-storage-trunk':[5.65,6.50]}

def coherent_layout(state):
    h=state['home'];d=h['domestic']
    if d.get('layout_version')!=3 or d['revision']!=0 or h.get('carried_furnishings') or h.get('wall_art') or any(o['state'].get('fabricated') for o in h['objects']):return state
    objects={o['id']:o for o in h['objects']}
    if any(i not in objects or objects[i]['room']!='studio' or objects[i]['position']!=pos or objects[i]['rotation']!=HOME_ROTATIONS.get(i,0) for i,pos in ILLUSTRATED_LAYOUT.items()):return state
    out=dict(state);h=deepcopy(h);out['home']=h;h['domestic']['layout_version']=4
    for o in h['objects']:
        if o['id'] in COHERENT_LAYOUT:o['position']=list(COHERENT_LAYOUT[o['id']])
    return out

def home_layout(state):
    h=state['home'];d=h['domestic']
    if d.get('layout_version',0)>=3:return state
    if d.get('layout_version')==2:
        # An edited or furnished home is not a blank slate, even if some coordinates still match.
        if d['revision']!=0 or h.get('carried_furnishings') or h.get('wall_art') or any(o['state'].get('fabricated') for o in h['objects']):return state
        objects={o['id']:o for o in h['objects']}
        if any(i not in objects or objects[i]['room']!='studio' or objects[i]['position']!=pos or objects[i]['rotation']!=HOME_ROTATIONS.get(i,0) for i,pos in HOME_LAYOUT.items()):return state
        out=dict(state);h=deepcopy(h);out['home']=h;h['domestic']['layout_version']=3
        for o in h['objects']:
            if o['id'] in ILLUSTRATED_LAYOUT:o['position']=list(ILLUSTRATED_LAYOUT[o['id']])
        return out
    if d['revision']!=0:
        if d.get('layout_version')!=1:return state
        objects={o['id']:o for o in h['objects']}
        if any(i not in objects or objects[i]['room']!='studio' or objects[i]['position']!=pos or objects[i]['rotation']!=0 for i,pos in PREVIOUS_HOME_LAYOUT.items()):return state
    out=dict(state);h=deepcopy(h);out['home']=h;h['domestic']['layout_version']=2
    for o in h['objects']:
        if o['structure']=='cottage' and o['room']=='studio' and o['id'] in HOME_LAYOUT:
            o['position']=list(HOME_LAYOUT[o['id']]);o['rotation']=HOME_ROTATIONS.get(o['id'],0)
    return out

def initialize(state):
    if 'domestic' in state['home']: return home_layout(state)
    out=dict(state);h=deepcopy(state['home']);out['home']=h
    tick=state['tick']; day=state['day']
    d=dict(version=1,introduced_tick=tick,revision=0,lots=[],next_lot=0,
           order={k:v[0] for k,v in GROCERIES.items()},delivery_enabled=True,
           next_delivery_day=day+3,delivery_gap=4,deliveries=0,last_delivery=None,
           spoiled_grams=0,consumed_grams=0,discarded_grams=0,
           finishes={},last_action=None,bath_litres=0,fire_ticks=0)
    h['domestic']=d
    for o in h['objects']:
        o['position']=_position(o);o['rotation']=0
        if o['affordance']=='pantry ingredient' and o['name'] in GROCERIES:
            amount=o['state'].pop('grams',0);o['state']['food_ledger']=True
            if amount>0:_lot(d,o['name'],amount,'pantry',GROCERIES[o['name']][2],tick)
    for id,name,kind,st,pos in [('dom-refrigerator','Refrigerator','cold storage',{'on':True,'temperature_c':4},[.7,3.2]),('dom-freezer','Freezer','frozen storage',{'on':True,'temperature_c':-18},[.7,5.8])]:
        o=_object(id,name,kind,st);o.update(position=pos,rotation=0);h['objects'].append(o)
    _delivery(d,tick)
    return home_layout(home_layout(out))

def advance(previous,state):
    # home.advance_home already carried domestic state and objects from previous.
    h=state['home']; d=deepcopy(h['domestic']); h['domestic']=d
    for lot in d['lots']:
        # Shelf lives are storage-specific proxies, not food safety guidance.
        rate=STORAGE_RATE[lot['storage']]
        if lot['storage']=='frozen' and GROCERIES.get(lot['name'],(0,'chilled',0))[1]=='frozen':rate=1.
        if lot['storage']=='pantry' and GROCERIES.get(lot['name'],(0,'chilled',0))[1] in ('chilled','frozen'):rate=8
        if lot['storage']=='chilled' and GROCERIES.get(lot['name'],(0,'chilled',0))[1]=='frozen':rate=4
        lot['age_days']+=rate/96
    expired=[l for l in d['lots'] if l['age_days']>=l['life_days']]
    d['spoiled_grams']+=sum(l['grams'] for l in expired)
    d['lots']=[l for l in d['lots'] if l['age_days']<l['life_days']]
    if state['day']>=d['next_delivery_day']:
        if d['delivery_enabled']:_delivery(d,state['tick'])
        d['next_delivery_day']+=d['delivery_gap'];d['delivery_gap']=7-d['delivery_gap']
    if d['fire_ticks']>0:
        d['fire_ticks']-=1
        if d['fire_ticks']==0:
            h['objects']=[dict(o,state=dict(o['state'],on=False)) if o['id']=='hearth-fireplace' else o for o in h['objects']]
    return state

def _num(v,lo,hi):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError(f'Number must be between {lo} and {hi}')
    return v

def _int(v,lo,hi):
    if type(v) is not int:raise ValueError('Whole number required')
    return _num(v,lo,hi)

def _bool(v):
    if type(v) is not bool:raise ValueError('Boolean required')
    return v

def _find(rows,id):
    for o in rows:
        if o['id']==id:return o
    raise ValueError('Unknown object or food lot')

def _room(structure,zone):
    if zone=='attic':return 'attic'
    if structure=='cottage':return zone if zone in ('bath','linen','stairs') else 'studio'
    return STRUCTURES[structure]['levels']['ground'][0]['id']

def apply(state,request):
    """Pure transaction: rejected actions leave original state untouched."""
    if not isinstance(request,dict):raise ValueError('Action object required')
    out=dict(state);h=deepcopy(state['home']);out['home']=h;d=h['domestic'];a=request.get('action')
    if request.get('revision')!=d['revision']:raise ValueError('Stale domestic revision; refresh and retry')
    if a in ('move','decorate','switch','wash'):
        o=_find(h['objects'],request.get('id')); st=o['state']
        if a=='move':
            if not o['movable']:raise ValueError('Fixture is fixed')
            building=request.get('structure');zone=request.get('zone')
            if building not in STRUCTURES or zone not in STRUCTURES[building]['zones']:raise ValueError('Unknown destination')
            room=_room(building,zone); level='attic' if room=='attic' else 'ground'
            rect=next(r['rect'] for r in STRUCTURES[building]['levels'][level] if r['id']==room)
            x,y=STRUCTURES[building]['zones'][zone];x=_num(request.get('x',x),rect[0],rect[0]+rect[2]);y=_num(request.get('y',y),rect[1],rect[1]+rect[3]);rotation=_num(request.get('rotation',0),0,359.999)
            o.update(structure=building,zone=zone,room=room,position=[x,y],rotation=rotation)
        elif a=='decorate':
            c=request.get('color');
            if not isinstance(c,str) or not PALETTE.fullmatch(c):raise ValueError('Use a hex color')
            if not o['movable']:raise ValueError('Use finish action for walls')
            st['color']=c.lower()
        elif a=='wash':
            if not o['movable'] or o['affordance'] not in ('cook','serve','eat','drink','prepare food','stir','mix','heat water'):raise ValueError('Not washable kitchenware')
            st['dirty']=False
        else:
            on=_bool(request.get('on'))
            if o['id']=='hearth-fireplace':
                if on and not st.get('on'):
                    fuel=next((f for f in h['objects'] if f['affordance']=='fuel'),None)
                    if fuel is None:raise ValueError('No firewood left')
                    h['objects'].remove(fuel);d['fire_ticks']=16
                if not on:d['fire_ticks']=0
                st['on']=on
            elif o['affordance']=='ventilate':
                st['open']=on;h['garden']['greenhouse']['vent_open']=any(x['state'].get('open') for x in h['objects'] if x['affordance']=='ventilate')
            elif o['affordance']=='light' or o['id']=='kitchen-stove':st['on']=on
            else:raise ValueError('Not a switchable fixture')
    elif a=='finish':
        room=request.get('room');c=request.get('color')
        if room not in ('studio','bath','linen','stairs','attic') or not isinstance(c,str) or not PALETTE.fullmatch(c):raise ValueError('Invalid cottage room or color')
        d['finishes'][room]=c.lower()
    elif a=='bath':
        d['bath_litres']=_int(request.get('litres'),0,180)
    elif a=='provision':
        # Independent of optional scheduled grocery orders and finite pantry lots.
        # Each explicit meal/water request is supplied directly, without a needs
        # meter, currency, stock debt, cooking requirement or ecological harvest.
        kind=request.get('kind')
        if kind=='meal':d['provided_meals']=d.get('provided_meals',0)+1
        elif kind=='water':d['provided_water_servings']=d.get('provided_water_servings',0)+1
        elif kind=='firewood':
            count=sum(o['structure']=='cottage' and o['affordance']=='fuel' for o in h['objects'])
            for i in range(max(0,3-count)):
                h['objects'].append(dict(id=f"provided-fuel-{d['revision']+1}-{i}",name='firewood bundle',
                    structure='cottage',room='studio',zone='hearth',movable=True,affordance='fuel',
                    position=list(STRUCTURES['cottage']['zones']['hearth']),rotation=0,state={'source':'free supplied wood'}))
        else:raise ValueError('Choose meal, water or firewood')
    elif a=='order':
        name=request.get('name');
        if name not in GROCERIES:raise ValueError('Unknown grocery')
        d['order'][name]=_int(request.get('grams'),0,4000)
    elif a=='deliveries':d['delivery_enabled']=_bool(request.get('enabled'))
    elif a in ('store','consume','discard'):
        lot=_find(d['lots'],request.get('id'))
        if a=='store':
            destination=request.get('storage')
            if destination not in STORAGE_RATE:raise ValueError('Unknown storage')
            if destination!=lot['storage'] and _used(d,destination)+lot['grams']>CAPACITY[destination]:raise ValueError('Storage full')
            lot['storage']=destination
        else:
            amount=_int(request.get('grams'),1,lot['grams']);lot['grams']-=amount;d[a+'d_grams' if a=='consume' else 'discarded_grams']+=amount
            if lot['grams']==0:d['lots'].remove(lot)
    elif a=='cook':
        name=request.get('name');ingredients=request.get('ingredients');pot=_find(h['objects'],request.get('id'))
        if not isinstance(name,str) or not 1<=len(name.strip())<=80 or not isinstance(ingredients,list) or not 1<=len(ingredients)<=12:raise ValueError('Name and ingredients required')
        if pot['name'] not in ('cast iron skillet','enameled Dutch oven','saucepan','baking dish') or pot['structure']!='cottage' or pot['state'].get('dirty'):raise ValueError('Clean cottage cookware required')
        if not _find(h['objects'],'kitchen-stove')['state'].get('on'):raise ValueError('Turn stove on first')
        seen=set();total=0
        for item in ingredients:
            if not isinstance(item,dict):raise ValueError('Invalid ingredient')
            lot=_find(d['lots'],item.get('id'))
            if lot['id'] in seen or lot['storage']=='frozen':raise ValueError('Use distinct, thawed ingredients')
            seen.add(lot['id']);g=_int(item.get('grams'),1,lot['grams']);lot['grams']-=g;total+=g
        if total>3000:raise ValueError('Batch too large')
        d['lots']=[l for l in d['lots'] if l['grams']>0]
        if _used(d,'chilled')+total>CAPACITY['chilled']:raise ValueError('Refrigerator full')
        _lot(d,'Prepared: '+name.strip(),total,'chilled',3,state['tick']);pot['state']['dirty']=True
    else:raise ValueError('Unknown action')
    d['revision']+=1;d['last_action']={'tick':state['tick'],'action':a,'revision':d['revision']}
    return out

def view(state):
    return {'tick':state['tick'],'day':state['day'],'domestic':state['home']['domestic'],'objects':state['home']['objects'],'structures':STRUCTURES,'catalog':GROCERIES,'capacity_grams':CAPACITY}
