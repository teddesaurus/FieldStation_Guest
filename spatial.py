"""Illustrative microsites, seasonal phenology and bird activity for FieldStation.
Patch moisture is a relative suitability proxy; no additional water is created.
"""
from collections import Counter
from ecology import clip

PATCHES = {
    'woodland': ('canopy', 'glade', 'deadwood', 'edge'),
    'meadow': ('dry_rise', 'flower_bank', 'hollow', 'edge'),
    'garden': ('bed_a', 'bed_b', 'compost', 'edge'),
    'wetland': ('sedge_bank', 'mudflat', 'shallow_pool', 'edge'),
    'pond': ('shore', 'shallows', 'open_water', 'deep_water'),
}
# Differences from habitat mean moisture and relative light, in patch order.
GRADIENTS = ((-.08,.65),(.02,1.25),(.10,.85),(-.04,1.25))
PATCH_LIMIT = 16
BIRDS = {'robin','finch','wren'}
INSECTS = {'bumblebee','grasshopper','dragonfly'}
FLOWER_WINDOWS = {'clover':(9,78),'goldenrod':(52,108)}


def season(day):
    return ('spring','summer','autumn','winter')[((day-1)%120)//30]


def breeding_season(day):
    return (day-1)%120 < 65


def is_flowering(o, day):
    window=FLOWER_WINDOWS.get(o['species'])
    return bool(window and o['stage']=='adult' and o['mass']>.13 and window[0]<=(day-1)%120<=window[1])


def stage(species, age, maturity):
    if species=='bumblebee':
        return 'egg' if age<1 else 'larva' if age<3 else 'pupa' if age<maturity else 'adult'
    if species=='dragonfly':
        return 'egg' if age<1 else 'aquatic_nymph' if age<maturity else 'adult'
    if species=='grasshopper':
        return 'egg' if age<1 else 'nymph' if age<maturity else 'adult'
    if species in BIRDS:
        return 'nestling' if age<5 else 'fledgling' if age<maturity else 'adult'
    return 'juvenile' if age<maturity else 'adult'


def choose_patch(b, habitat, species, preferred=None):
    names=PATCHES[habitat]
    allowed=list(range(4))
    if habitat=='pond' and species=='dragonfly': allowed=[0,1]
    if habitat=='wetland' and species=='dragonfly': allowed=[1,2]
    counts=Counter(o.get('patch') for o in b['organisms'] if o['habitat']==habitat)
    allowed=[i for i in allowed if counts[names[i]]<PATCH_LIMIT]
    if not allowed: return None
    if preferred in names and names.index(preferred) in allowed: return preferred
    return names[min(allowed,key=lambda i:(counts[names[i]],i))]


def micro_weather(weather, h, patch):
    i=PATCHES[h].index(patch)
    offset,light=GRADIENTS[i]
    # Pond depth order is unlike terrestrial dry-to-wet sites.
    if h=='pond': offset,light=((-0.12,1.15),(-.04,1.05),(.04,.8),(.12,.45))[i]
    return {'water':clip(weather[h]['water']+offset), 'light':clip(weather[h]['light']*light), 'temperature':weather[h]['temperature']+offset*3}


def fungal_links(b):
    """Within-habitat adjacent colonies form potential saprotrophic links.
    Transfer stored energy between colonies, not nutrients from nowhere.
    This is a stylized connection model, not a claim about oyster mycorrhiza.
    """
    colonies=sorted((o for o in b['organisms'] if o['guild']=='fungus' and o['energy']>0),key=lambda o:o['id'])
    links=[]
    for i,a in enumerate(colonies):
        for c in colonies[i+1:]:
            if a['habitat']!=c['habitat'] or a['species']!=c['species']: continue
            names=PATCHES[a['habitat']]
            if abs(names.index(a['patch'])-names.index(c['patch']))>1: continue
            flow=(a['energy']-c['energy'])*.08
            a['energy']-=flow; c['energy']+=flow
            links.append({'a':a['id'],'b':c['id'],'transfer':flow})
    return links


def bird_sightings(s):
    """Deterministic dawn/daytime activity, no audio recording or model call."""
    sky=s.get('environment',{}).get('sky',{})
    sunrise=sky.get('sunrise',300); sunset=sky.get('sunset',1140)
    if not sunrise<=s['minute']<=sunset: return []
    dawn=sunrise<=s['minute']<=sunrise+150
    birds=[]
    for o in s['biosphere']['organisms']:
        if o['species'] not in BIRDS or o['stage']=='nestling': continue
        singing=dawn and o['stage']=='adult' and o['energy']>.35 and breeding_season(s['day']) and (s['tick']+o['id'])%3==0
        birds.append({'id':o['id'],'species':o['species'],'habitat':o['habitat'],'patch':o['patch'],'activity':'singing' if singing else 'active'})
    return birds
