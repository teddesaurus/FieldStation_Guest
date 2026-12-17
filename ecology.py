"""Equal-area toy catchment. Water stores are mm-equivalent, not measured depths."""
import math
import random
from environment import sky, canopy

# capacity, shade, initial cover multiplier, moisture optimum
HABITATS = {'woodland': (120,.75,1.7,.55), 'meadow': (80,.10,1.3,.45),
            'garden': (95,.15,.65,.55), 'wetland': (150,.20,1.1,.85),
            'pond': (300,0,.35,.85)}

def clip(x, lo=0, hi=1):
    return max(lo,min(hi,x))

def migrate(s):
    """Initialize new habitat fields at the upgrade boundary; never rewrite history."""
    if s.get('schema') == 2:
        return s
    out = dict(s)
    out['schema'] = 2
    out['habitats'] = {}
    for name,(cap,shade,mult,opt) in HABITATS.items():
        moisture = s['pond_level'] if name=='pond' else clip(s['soil_water'] + (.22 if name=='wetland' else 0))
        out['habitats'][name] = dict(water=cap*moisture, cover=clip(s['plant_cover']*mult), litter=.1, light=0, temperature=s['air_c'])
    out['water_budget'] = None
    return out

def step_landscape(state, biological=False):
    s=migrate(state)
    tick=s['tick']+1
    day,minute=divmod(360+tick*15,1440)
    celestial=sky(day+1,minute)
    season=celestial['season_index']
    sun=max(0,math.sin(math.radians(celestial['sun']['altitude'])))
    tree_cover=canopy(s.get('biosphere',{})) if biological else 1.0
    rng=random.Random(4187+tick)
    air=11+12*sun+8*season+rng.uniform(-.5,.5)
    rain=round(rng.uniform(.3,2.2),3) if rng.random()<.10 else 0.0
    h={k:dict(v) for k,v in s['habitats'].items()}
    before=sum(v['water'] for v in h.values())
    transfers={}; evaporation=0.; outflow=0.
    # Transfer from pre-rain stores: upstream water arrives after a tick.
    for source,target,threshold,rate in [('woodland','wetland',.65,.035),('meadow','wetland',.60,.045),('garden','wetland',.70,.03),('wetland','pond',.65,.04)]:
        cap=HABITATS[source][0]
        if source=='woodland':
            threshold=.45+.20*tree_cover; rate=.035+.025*(1-tree_cover)
        flow=min(h[source]['water'], max(0,s['habitats'][source]['water']-cap*threshold)*rate)
        h[source]['water']-=flow; h[target]['water']+=flow
        transfers[source+'_'+target]=flow
    # Rain, evaporation and overflow. Topological order routes overflow downstream.
    for name,(cap,shade,mult,opt) in HABITATS.items():
        v=h[name]
        if name=='woodland':
            shade=.08+.67*tree_cover
            # Reduced canopy allows a larger prompt runoff fraction.
            quick=rain*.25*(1-tree_cover); h['wetland']['water']+=quick
            transfers['woodland_wetland']+=quick
        else: quick=0.
        v['water']+=rain-quick
        light=sun*(1-shade)
        evap=min(v['water'],(.025+.16*light)*(1 if name=='pond' else .4+.6*v['cover']))
        v['water']-=evap; evaporation+=evap
        excess=max(0,v['water']-cap); v['water']-=excess
        if name=='pond': outflow+=excess
        else:
            target='pond' if name=='wetland' else 'wetland'
            h[target]['water']+=excess
            key=name+'_'+target; transfers[key]=transfers.get(key,0)+excess
        if name=='pond':
            drain=max(0,v['water']-.72*cap)*.025
            v['water']-=drain; outflow+=drain
        moisture=v['water']/cap
        thermal=clip((air-2)/18)
        suitability=clip(1-abs(moisture-opt)/.55)
        growth=.002*light*thermal*suitability*(1-v['cover'])*(.5+.5*v['litter'])
        loss=.0007*(1-suitability)*v['cover']
        if not biological:
            v['cover']=clip(v['cover']+growth-loss)
            v['litter']=clip(v['litter']+loss+.00015*v['cover']-.0005*thermal*moisture*v['litter'])
        v['light']=light
        v['shade']=shade
        v['temperature']=air-2*shade*sun if name!='pond' else v['temperature']+.04*(air-v['temperature'])
    after=sum(v['water'] for v in h.values())
    return dict(schema=2,tick=tick,day=day+1,minute=minute,air_c=air,rain_mm=rain,
                soil_water=sum(h[k]['water']/HABITATS[k][0] for k in ('woodland','meadow','garden'))/3,
                pond_level=h['pond']['water']/HABITATS['pond'][0],plant_cover=sum(v['cover'] for v in h.values())/5,
                habitats=h,water_budget=dict(before=before,rain=rain*5,evaporation=evaporation,outflow=outflow,after=after,
                residual=after-before-rain*5+evaporation+outflow,transfers=transfers))
