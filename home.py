"""Built environment. Geometry in local metres; domestic state is independent of biology."""
from copy import deepcopy
from furnishings import manifest, extra_manifest
from garden_buildings import structures, initialize_garden, advance_garden

STRUCTURES = {
    'cottage': {'site':'home:cottage','name':'Cottage','roof':'thatched gable','walls':'limewashed timber and stone','floor':'hardwood','width':8,'depth':7,
        'levels': {'ground': [
            {'id':'studio','name':'Open studio','rect':[0,0,6,7],'private':False},
            {'id':'bath','name':'Bathroom','rect':[6,0,2,3],'private':True},
            {'id':'linen','name':'Linen closet','rect':[6,3,2,1.5],'private':True},
            {'id':'stairs','name':'Attic stairs','rect':[6,4.5,2,2.5],'private':False}],
            'attic':[{'id':'attic','name':'Unfurnished attic','rect':[0,0,8,7],'private':False}]},
        'doors':[{'from':'outside','to':'studio','at':[3,7]},{'from':'studio','to':'bath','at':[6,1.5]},{'from':'studio','to':'linen','at':[6,3.75]},{'from':'studio','to':'stairs','at':[6,5.7]},{'from':'stairs','to':'attic','kind':'stairs'}],
        'windows':[{'zone':'studio','wall':'north','at':[2,0]},{'zone':'studio','wall':'west','at':[0,3]},{'zone':'studio','wall':'south','at':[1,7]},{'zone':'bath','wall':'east','at':[8,1]}],
        'zones':{'hearth':[1.2,1.4],'reading':[2.9,1.3],'bed':[4.8,1.4],'kitchen':[1.2,4.9],'dining':[3.7,4.5],'entry':[3,6.6],'desk':[4.7,3.0],'bath':[7,1.5],'linen':[7,3.75],'stairs':[7,5.7],'attic':[4,3.5]}},
    'workshop': {'site':'home:workshop','name':'Detached workshop','roof':'simple timber gable','walls':'timber','floor':'wood planks','width':5,'depth':4,
        'levels':{'ground':[{'id':'workroom','name':'Open workroom','rect':[0,0,5,4],'private':False}]},
        'doors':[{'from':'outside','to':'workroom','at':[2.5,4]}], 'windows':[{'zone':'workroom','wall':'north','at':[2.5,0]}],
        'zones':{'bench':[1.4,1],'storage':[4,1],'workroom':[2.5,3]}}
}

STRUCTURES.update(structures())

def initialize_home(state):
    if state.get('home',{}).get('version',0)>=2: return state
    out=dict(state); old=state.get('home')
    if old is None:
        old={'version':1,'introduced_tick':state['tick'],'objects':manifest(),
             'indoors':{k:{'temperature_c':max(8,min(21,state['air_c'])),'daylight':0.,'sheltered':True} for k in ('cottage','workshop')}}
    h=dict(old,version=2,objects=list(old['objects']),indoors=deepcopy(old['indoors']))
    existing={o['id'] for o in h['objects']}
    h['objects'].extend(o for o in extra_manifest() if o['id'] not in existing)
    h['garden']=initialize_garden(state)
    for k in ('greenhouse','shed'):
        h['indoors'][k]={'temperature_c':state['air_c'],'daylight':0.,'sheltered':True}
    out['home']=h
    return out

def advance_home(previous, state):
    old=initialize_home(previous)['home']; h=dict(old, indoors=deepcopy(old['indoors']))
    sun=max(0.,state['environment']['sky']['sun']['altitude'])
    for name,v in h['indoors'].items():
        heat=any(o['id']=='hearth-fireplace' and o['state'].get('on') for o in h['objects']) if name=='cottage' else False
        target=state['air_c']+ (12 if heat else 0)+min(3,sun/30)
        v['temperature_c']+= (target-v['temperature_c'])*(.025 if name=='cottage' else .06)
        # Unconditional background shelter comfort; hearth remains optional.
        # This is a local simulation rule, not a modeled energy system.
        if name=='cottage':v['temperature_c']=max(18.,v['temperature_c'])
        v['daylight']=round(min(1,sun/45)*(.55 if state['rain_mm'] else 1),3)
    h['garden']=advance_garden(old['garden'],state)
    g=h['garden']['greenhouse']; h['indoors']['greenhouse'].update(temperature_c=g['temperature_c'],daylight=g['light'])
    state['home']=h
    return state

def home_view(state):
    s=initialize_home(state)
    return {'tick':s['tick'],'structures':deepcopy(STRUCTURES),'home':deepcopy(s['home']), 'rain':s['rain_mm']>0,
            'note':'Structural and inventory preview; domestic actions are available separately. No domestic actor, planting, irrigation, physical utility model or actual tool execution yet.'}
