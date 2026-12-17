"""Bounded, deterministic individual-based toy ecology; no model or network calls.

A daily biology update uses mean habitat conditions since the previous midnight.
Biomass, energy and nutrient units are illustrative, not physical measurements.
"""
from collections import Counter
from copy import deepcopy
import random
from environment import initial_environment, update_environment, dormant, nest_capacity, canopy
from ecology import HABITATS, clip, migrate as landscape_migrate, step_landscape
from spatial import (PATCHES, BIRDS, INSECTS, choose_patch, micro_weather,
                     stage, season, is_flowering, breeding_season, fungal_links, bird_sightings)

# habitat graph is deliberately distinct from directed water flow
NEIGHBORS = {'woodland':('meadow','wetland'), 'meadow':('woodland','garden','wetland'),
             'garden':('meadow','wetland'), 'wetland':('woodland','meadow','garden','pond'),
             'pond':('wetland',)}
# guild, suitable habitats, moisture optimum, maturation days, lifespan days, max mass
SPECIES = {
    'oak': ('plant',('woodland',),.55,180,12000,3.0),
    'fern': ('plant',('woodland','wetland'),.70,14,380,.65),
    'bluestem': ('plant',('meadow','garden'),.45,18,600,.8),
    'clover': ('plant',('meadow','garden'),.50,10,180,.45),
    'goldenrod': ('plant',('meadow','garden'),.45,18,450,.65),
    'sedge': ('plant',('wetland',),.87,15,500,.8),
    'pondweed': ('plant',('pond',),.85,10,240,.6),
    'oyster_fungus': ('fungus',('woodland','wetland','garden'),.72,5,160,.4),
    'bumblebee': ('pollinator',('woodland','meadow','garden','wetland'),.55,4,80,.08),
    'grasshopper': ('herbivore',('meadow','garden','wetland'),.45,6,100,.12),
    'earthworm': ('detritivore',('woodland','meadow','garden','wetland'),.65,12,320,.12),
    'field_mouse': ('herbivore',('woodland','meadow','garden'),.50,18,500,.3),
    'dragonfly': ('predator',('wetland','pond','meadow'),.75,9,120,.1),
    'frog': ('predator',('wetland','pond'),.85,25,700,.35),
    'snail': ('herbivore',('pond','wetland'),.85,12,350,.14),
    'robin': ('bird',('woodland','meadow','garden','wetland'),.55,12,700,.20),
    'finch': ('bird',('woodland','meadow','garden'),.50,12,700,.15),
    'wren': ('bird',('woodland','garden','wetland'),.65,12,700,.12),
}
FLOWERING = {'clover','goldenrod'}
MAX_ORGANISMS = 200
MAX_SEEDS = 180
MAX_LOCAL = 44

def spawn(b, species, habitat, tick, age=0, mass=None, parent_id=None, preferred_patch=None):
    guild, homes, opt, mature, life, maximum = SPECIES[species]
    if habitat not in homes or len(b['organisms']) >= MAX_ORGANISMS:
        return None
    if sum(o['habitat']==habitat for o in b['organisms']) >= MAX_LOCAL:
        return None
    # Finite niches in each cell, independent of the global computational cap.
    limit=3 if species=='oak' else 5 if guild in ('fungus','predator') else 8
    if sum(o['habitat']==habitat and o['species']==species for o in b['organisms'])>=limit:
        return None
    patch=choose_patch(b,habitat,species,preferred_patch)
    if patch is None: return None
    oid = b['next_id']; b['next_id'] += 1
    o = dict(id=oid,species=species,guild=guild,habitat=habitat,age=age,
             mass=maximum*(.18 if age<mature else .75) if mass is None else mass,
             energy=.8,born_tick=None if age else tick,introduced_tick=tick,
             stage=stage(species,age,mature),patch=patch,parent_id=parent_id,
             flowering=False)
    b['organisms'].append(o)
    return o

def _initialize_v4(state):
    """Keep old snapshots intact; introductions occur at the upgrade boundary."""
    if state.get('schema') == 4 and 'biosphere' in state:
        return deepcopy(state)
    if state.get('schema') == 3 and 'biosphere' in state:
        s=deepcopy(state); s['schema']=4; b=s['biosphere']
        old=b['organisms']; b['organisms']=[]
        for o in old:
            o['patch']=choose_patch(b,o['habitat'],o['species']) or PATCHES[o['habitat']][0]
            o['stage']=stage(o['species'],o['age'],SPECIES[o['species']][3])
            o['parent_id']=None; o['flowering']=is_flowering(o,s['day']); b['organisms'].append(o)
        b['migration_relocations']=[]
        for o in b['organisms']:
            if o['species']=='dragonfly' and o['stage']!='adult' and o['habitat']=='meadow':
                for h in ('wetland','pond'):
                    patch=choose_patch(b,h,o['species'])
                    if patch and sum(p['habitat']==h for p in b['organisms'])<MAX_LOCAL:
                        b['migration_relocations'].append(dict(id=o['id'],from_habitat='meadow',to_habitat=h,tick=s['tick']))
                        o['habitat']=h; o['patch']=patch; break
        # Birth dates and past patch positions are unknown. Do not backfill.
        for sp in sorted(BIRDS):
            for h in SPECIES[sp][1]:
                spawn(b,sp,h,s['tick'],age=SPECIES[sp][3])
        b['fungal_links']=[]; b['bird_sightings']=[]; b['season']=season(s['day'])
        return s
    s = deepcopy(landscape_migrate(state))
    s['schema'] = 4
    b = dict(next_id=1,organisms=[],seeds=[],nutrients={k:.7 for k in HABITATS},
             litter={k:v['litter']*8 for k,v in s['habitats'].items()},
             accum={k:dict(water=0.,light=0.,temperature=0.,oxygen=0.) for k in HABITATS},
             samples=0,last_daily_tick=None,events=[],daily={},fungal_links=[],bird_sightings=[],season=season(s['day']))
    for sp,(_,homes,_,mature,_,_) in SPECIES.items():
        for h in homes:
            for i in range(1 if sp in BIRDS else 2 if sp!='oak' else 3):
                o=spawn(b,sp,h,s['tick'],age=mature if i%2==0 or sp in BIRDS or (sp=='dragonfly' and h=='meadow') else mature//2)
                if o: o['flowering']=is_flowering(o,s['day'])
    s['biosphere']=b
    # Retain legacy cover for the initial boundary; next biological day replaces it.
    return s

def initialize(state):
    if state.get('schema')==5 and 'environment' in state:
        return deepcopy(state)
    s=_initialize_v4(state); s['schema']=5
    s['environment']=initial_environment(s,{h:v[0] for h,v in HABITATS.items()})
    # The previous partial day lacks the new aquatic/soil measurements.
    b=s['biosphere']; b['samples']=0
    b['accum']={k:dict(water=0.,light=0.,temperature=0.,oxygen=0.) for k in HABITATS}
    for o in b['organisms']:
        o['dormant']=dormant(o,s['day'],s['habitats'][o['habitat']]['temperature'])
        o['flowering']=is_flowering(o,s['day']) and not o['dormant']
    s['environment']['dormant_plants']=sum(o['dormant'] for o in b['organisms'])
    b['bird_sightings']=bird_sightings(s)
    return s

def daily_step(s):
    b=s['biosphere']; rng=random.Random(73129+s['tick']); organisms=b['organisms']
    weather={k:{x:v[x]/max(1,b['samples']) for x in v} for k,v in b['accum'].items()}
    events=[]; births=Counter(); deaths=Counter(); visits=Counter(); moved=0; consumed=0.; decomposed=0.
    bird_feeds=Counter(); stage_changes=0
    # Woody debris gradually becomes litter, rather than appearing instantly.
    for wood in b.setdefault('deadwood',[]):
        decay=min(wood['mass'],wood['mass']*.01);wood['mass']-=decay;b['litter'][wood['habitat']]+=decay
    b['deadwood']=[w for w in b['deadwood'] if w['mass']>0]
    env=s['environment']; nests={h:nest_capacity(h,organisms) for h in HABITATS if h!='pond'}
    nectar={}; dormant_count=0
    for o in organisms:
        o['flowering']=is_flowering(o,s['day'])
        o['dormant']=dormant(o,s['day'],weather[o['habitat']]['temperature'])
        if o['dormant']: o['flowering']=False; dormant_count+=1
        if o['flowering']: nectar[o['id']]=max(0.,o['mass']*.36)
    nectar_initial=sum(nectar.values())
    # Plants compete for space and nutrients. Leaf litter returns organic material.
    for h in HABITATS:
        plants=[o for o in organisms if o['habitat']==h and o['guild']=='plant']
        for o in plants:
            crowd=sum(p['mass'] for p in plants if p['patch']==o['patch'])/5
            _,_,opt,_,_,maximum=SPECIES[o['species']]
            w=micro_weather(weather,h,o['patch']); fit=clip(1-abs(w['water']-opt)/.60)
            temp=clip((w['temperature']-1)/18)
            light=clip(w['light']*(9 if o['species'] in ('oak','fern') else 5))
            grow=min(maximum-o['mass'], .24*fit*temp*light*clip(1-crowd)*b['nutrients'][h])
            if o['dormant']: grow=0
            if h=='pond': grow*=clip(weather[h]['oxygen']/4)
            grow=max(0,grow); loss=min(o['mass'],(.002 if o['species']=='oak' else .006)*o['mass']+.012*(1-fit)*o['mass'])
            o['mass']+=grow-loss; b['litter'][h]+=loss; b['nutrients'][h]=max(0,b['nutrients'][h]-grow*.1)
            o['energy']=clip(o['energy']+(.02*fit-.012 if o['dormant'] else .10*fit-.075))
    # Animals can move along habitat edges. Feeding changes prey/plant/litter stocks.
    for o in list(organisms):
        guild=o['guild']; h=o['habitat']; sp=o['species']; _,homes,opt,_,_,maximum=SPECIES[sp]
        if guild in ('plant','fungus') or o['energy']<=0: continue
        mobile=o['stage'] not in ('egg','pupa','nestling','larva') and not (sp=='dragonfly' and o['stage']!='adult')
        if mobile and rng.random()<.28:
            options=[x for x in NEIGHBORS[h] if x in homes and sum(p['habitat']==x for p in organisms)<MAX_LOCAL]
            if options:
                target=rng.choice(options); patch=choose_patch(b,target,sp)
                if patch is not None: o['habitat']=h=target; o['patch']=patch; moved+=1
        if mobile and rng.random()<.35:
            patch=choose_patch(b,h,sp)
            if patch and patch!=o['patch']: o['patch']=patch; moved+=1
        local=lambda p: p['habitat']==h and (p['patch']==o['patch'] or mobile and abs(PATCHES[h].index(p['patch'])-PATCHES[h].index(o['patch']))<=1)
        if o['stage'] in ('egg','pupa'): continue
        food=0.
        if guild=='pollinator':
            flowers=[p for p in organisms if local(p) and p['flowering'] and nectar.get(p['id'],0)>0]
            if o['stage']=='larva':
                # Simplified provisioning by local adults; no direct flower visits.
                food=.035 if any(p['species']==sp and p['stage']=='adult' and p['habitat']==h and p['energy']>.35 for p in organisms) else 0
            elif flowers:
                p=rng.choice(flowers); food=min(.15,nectar[p['id']]); nectar[p['id']]-=food; visits[p['id']]+=1
        elif guild=='herbivore':
            plants=[p for p in organisms if local(p) and p['guild']=='plant' and p['mass']>.07]
            if plants:
                p=rng.choice(plants); food=min(.022,p['mass']*.08); p['mass']-=food; consumed+=food
        elif guild=='detritivore':
            food=min(.06,b['litter'][h]); b['litter'][h]-=food; b['nutrients'][h]=clip(b['nutrients'][h]+food*.3); decomposed+=food
        elif guild=='predator':
            prey=[p for p in organisms if local(p) and p['species'] in ('grasshopper','bumblebee','snail','earthworm') and p['energy']>0]
            if prey and rng.random()<.12:
                p=rng.choice(prey); food=p['mass']; p['energy']=0; p['mass']=0; p['killed_by']=o['id']; consumed+=food
                events.append(dict(kind='predation',id=o['id'],prey_id=p['id'],habitat=h))
        elif guild=='bird':
            if o['stage']=='nestling':
                food=.035 if any(p['id']!=o['id'] and p['species']==sp and p['stage']=='adult' and p['habitat']==h and p['energy']>.35 for p in organisms) else 0
            elif sp=='finch':
                seeds=[p for p in b['seeds'] if p['habitat']==h]
                if seeds and rng.random()<.5: b['seeds'].remove(rng.choice(seeds)); food=.075; bird_feeds[sp]+=1
            else:
                prey=[p for p in organisms if local(p) and p['species'] in (('earthworm','grasshopper') if sp=='robin' else ('grasshopper','bumblebee')) and p['energy']>0]
                if prey and rng.random()<.12:
                    p=rng.choice(prey); food=p['mass']; p['energy']=0; p['mass']=0; p['killed_by']=o['id']; consumed+=food; bird_feeds[sp]+=1
                    events.append(dict(kind='predation',id=o['id'],prey_id=p['id'],habitat=h))
        metabolism=.018 if guild=='bird' else .035 if guild=='predator' else .045
        if guild=='pollinator' and not breeding_season(s['day']): metabolism=.012
        if (s['day']-1)%120>=90 and guild in ('herbivore','detritivore','predator'): metabolism*=.55
        if h in ('pond','wetland') and (sp in ('frog','snail') or sp=='dragonfly' and o['stage']!='adult'):
            metabolism+=.08*clip((4-weather[h]['oxygen'])/4)
        o['energy']=clip(o['energy']-metabolism+food*3.3)
        o['mass']=min(maximum,o['mass']+.015*o['energy'])
    # Fungal colonies decompose litter, release nutrient index, reproduce locally.
    for o in organisms:
        if o['guild']!='fungus': continue
        h=o['habitat']; w=micro_weather(weather,h,o['patch']); fit=clip(1-abs(w['water']-.72)/.65)*clip((w['temperature']+2)/18)
        decay=min(b['litter'][h],.11*fit*o['mass']); b['litter'][h]-=decay
        b['nutrients'][h]=clip(b['nutrients'][h]+decay*.55); decomposed+=decay
        o['mass']=clip(o['mass']+decay*.35-.003,0,SPECIES[o['species']][-1]); o['energy']=clip(o['energy']-.018+decay*3)
    b['fungal_links']=fungal_links(b)
    # Age, maturation and mortality. Dead material feeds the detrital pool.
    survivors=[]
    for o in organisms:
        o['age']+=1; sp=o['species']; _,_,_,mature,life,_=SPECIES[sp]
        previous=o['stage']; o['stage']=stage(sp,o['age'],mature)
        if previous!=o['stage']:
            stage_changes+=1; events.append(dict(kind='development',id=o['id'],species=sp,habitat=o['habitat'],stage=o['stage']))
        cause='predation' if 'killed_by' in o else 'age' if o['age']>=life else 'low biomass' if o['mass']<min(.025,SPECIES[sp][-1]*.10) else 'energy' if o['energy']<=0 else None
        if cause:
            if sp=='oak':b.setdefault('deadwood',[]).append(dict(id=o['id'],habitat=o['habitat'],patch=o['patch'],mass=o['mass']*.65))
            else:b['litter'][o['habitat']]+=o['mass']*.65
            deaths[sp]+=1; events.append(dict(kind='death',id=o['id'],species=sp,reason=cause,habitat=o['habitat']))
        else: survivors.append(o)
    b['organisms']=survivors
    # Reproduction is optional and resource dependent; flowering plants need visits.
    for o in list(survivors):
        if o['stage']!='adult' or o['energy']<.45: continue
        sp=o['species']; h=o['habitat']; guild=o['guild']; _,homes,_,_,_,maximum=SPECIES[sp]
        if guild=='plant':
            if o.get('dormant'): continue
            if len(b['seeds'])>=MAX_SEEDS or o['mass']<maximum*.30: continue
            chance=.10 if sp not in FLOWERING else min(.45,.08*visits[o['id']]) if o['flowering'] else 0
            if rng.random()<chance:
                choices=[h]+[x for x in NEIGHBORS[h] if x in homes]; target=rng.choice(choices)
                b['seeds'].append(dict(species=sp,habitat=target,parent_id=o['id'],age=0))
                o['mass']*=.99
        else:
            mates=any(p['id']!=o['id'] and p['species']==sp and p['habitat']==h and p['stage']=='adult' and p['energy']>0 for p in survivors)
            if guild=='bird' and not breeding_season(s['day']): continue
            if sp=='bumblebee':
                if not breeding_season(s['day']) or sum(p['species']==sp and p['habitat']==h and p['stage']!='adult' for p in b['organisms'])>=nests.get(h,0)*3: continue
            if sp=='dragonfly' and h not in ('pond','wetland'): continue
            if (guild=='fungus' or mates) and rng.random()<(.045 if guild=='fungus' else .035):
                child=spawn(b,sp,h,s['tick'],parent_id=o['id'],preferred_patch=o['patch']);
                if child:
                    o['energy']=clip(o['energy']-.10); births[sp]+=1; events.append(dict(kind='birth',id=child['id'],species=sp,parent_id=o['id'],habitat=h))
    waiting=[]
    for seed in b['seeds']:
        seed['age']+=1; sp=seed['species']; h=seed['habitat']; w=weather[h]
        fit=clip(1-abs(w['water']-SPECIES[sp][2])/.55)
        if seed['age']>=2 and (s['day']-1)%120<90 and w['temperature']>5 and rng.random()<.16*fit:
            child=spawn(b,sp,h,s['tick'],parent_id=seed['parent_id'])
            if child:
                births[sp]+=1; events.append(dict(kind='germination',id=child['id'],species=sp,parent_id=seed['parent_id'],habitat=h)); continue
        if seed['age']<90: waiting.append(seed)
    b['seeds']=waiting
    # Regional dispersal: a small, explicit exchange with the surrounding landscape.
    # Immigration is not a forced rescue of extinct local populations.
    for sp,(guild,homes,_,mature,_,_) in SPECIES.items():
        if rng.random() >= .045: continue
        h=rng.choice(homes)
        if guild=='plant':
            if len(b['seeds'])<MAX_SEEDS:
                b['seeds'].append(dict(species=sp,habitat=h,parent_id=None,age=0))
                events.append(dict(kind='seed_arrival',species=sp,habitat=h))
        else:
            newcomer=spawn(b,sp,h,s['tick'],age=mature)
            if newcomer: events.append(dict(kind='immigration',id=newcomer['id'],species=sp,habitat=h))
    for h,v in s['habitats'].items():
        v['cover']=clip(sum(o['mass'] for o in b['organisms'] if o['habitat']==h and o['guild']=='plant')/12)
        v['litter']=clip(b['litter'][h]/8)
    s['plant_cover']=sum(v['cover'] for v in s['habitats'].values())/5
    for o in b['organisms']:
        o['dormant']=dormant(o,s['day'],weather[o['habitat']]['temperature'])
        o['flowering']=is_flowering(o,s['day']) and not o['dormant']
    env['dormant_plants']=sum(o['dormant'] for o in b['organisms'])
    env['pollinators']=dict(nests=nests,nectar_produced=nectar_initial,nectar_used=nectar_initial-sum(nectar.values()),visits=sum(visits.values()))
    b['last_daily_tick']=s['tick']; b['events']=events
    b['daily']=dict(births=dict(births),deaths=dict(deaths),pollination_visits=sum(visits.values()),movement=moved,consumed=consumed,decomposed=decomposed,weather_samples=b['samples'],bird_feeds=dict(bird_feeds),stage_changes=stage_changes)
    b['samples']=0; b['accum']={k:dict(water=0.,light=0.,temperature=0.,oxygen=0.) for k in HABITATS}

def advance(state):
    old=initialize(state)
    base=dict(old,schema=2)
    s=step_landscape(base, biological=True); s['schema']=5; s['biosphere']=b=old['biosphere']
    update_environment(s,old,{h:v[0] for h,v in HABITATS.items()})
    for h,v in s['habitats'].items():
        a=b['accum'][h]; a['water']+=v['water']/HABITATS[h][0]; a['light']+=v['light']; a['temperature']+=v['temperature']; a['oxygen']+=s['environment']['aquatic'].get(h,{}).get('oxygen',8.)
    b['samples']+=1
    if s['minute']==0:
        if b['samples']==96:
            daily_step(s)
        else:
            # First partial day after initialization is not a full biological day.
            b['samples']=0
            b['accum']={k:dict(water=0.,light=0.,temperature=0.,oxygen=0.) for k in HABITATS}
    b['season']=season(s['day']); b['bird_sightings']=bird_sightings(s)
    for h,v in s['environment']['soil'].items():
        v['organic']=clip(b['litter'][h]/8); v['available_nutrients']=b['nutrients'][h]
    s['environment']['canopy']=canopy(b)
    return s
