"""Small unheated greenhouse and shed. Roof catchment is a separate local ledger.
No gardening actions or artificial plant generation are performed here.
"""
import math

GREENHOUSE_AREA = 12.0  # horizontal roof projection, m2
SHED_AREA = 6.0
BARREL_CAPACITY = 200.0  # litres
COLLECTION_EFFICIENCY = .85

def structures():
    return {
        'greenhouse': {'site':'home:greenhouse','name':'Greenhouse','roof':'glazed gable','walls':'timber and glass','floor':'gravel and brick','width':4,'depth':3,
            'levels':{'ground':[{'id':'glasshouse','name':'Open greenhouse','rect':[0,0,4,3],'private':False}]},
            'doors':[{'from':'outside','to':'glasshouse','at':[2,3]}],
            'windows':[{'zone':'glasshouse','wall':'north','at':[2,0]}],
            'zones':{'grow_bench':[.85,1.25],'potting':[3.2,1.25],'glasshouse':[2,2.5]}},
        'shed': {'site':'home:shed','name':'Garden shed','roof':'timber gable with gutter','walls':'timber','floor':'wood planks','width':3,'depth':2,
            'levels':{'ground':[{'id':'shed_room','name':'Garden store','rect':[0,0,3,2],'private':False}]},
            'doors':[{'from':'outside','to':'shed_room','at':[1.5,2]}], 'windows':[],
            'zones':{'garden_tools':[.55,.7],'garden_stock':[2.4,.7],'shed_room':[1.5,1.6]}}
    }

def initialize_garden(state):
    return {'version':1,'introduced_tick':state['tick'],'greenhouse':{'temperature_c':state['air_c'],'humidity':.65,'vent_open':False,'solar_gain_c':0.,'condensation':0.,'light':0.,'frost':state['air_c']<0,'heat_stress':state['air_c']>32},
            'rain_barrel':{'litres':0.,'capacity_l':BARREL_CAPACITY,'collected_total_l':0.,'overflow_total_l':0.,'last_collected_l':0.,'last_overflow_l':0.,'last_roof_rain_l':0.,'last_uncaptured_l':0.,'residual_l':0.}}

def advance_garden(old,state):
    g=dict(old['greenhouse']); b=dict(old['rain_barrel']); air=state['air_c']; rain=state['rain_mm']; altitude=state['environment']['sky']['sun']['altitude']
    sunlight=max(0.,math.sin(math.radians(altitude)))*(.35 if rain else 1.)
    vent=bool(g['vent_open']); gain=sunlight*(5 if vent else 22)
    target=air+gain
    g['temperature_c']+=(target-g['temperature_c'])*(.24 if vent else .11)
    # Bounded relative-humidity proxy; cooler surfaces promote condensation.
    outdoor=.95 if rain else .62-.20*sunlight
    target_h=min(1.,max(.15,outdoor+(.12 if not vent else 0)-.018*max(0,g['temperature_c']-air)))
    g['humidity']+=(target_h-g['humidity'])*(.25 if vent else .10)
    g['condensation']=max(0.,g['humidity']-.82)
    g.update(solar_gain_c=gain,light=sunlight*.72,frost=g['temperature_c']<0,heat_stress=g['temperature_c']>32)
    # Only shed roof is connected. 1 mm x 1 m2 = 1 L. Separate from the
    # coarse equal-area landscape ledger; no double-counting within either ledger.
    roof=rain*SHED_AREA; captured=roof*COLLECTION_EFFICIENCY
    before=b['litres']; overflow=max(0.,before+captured-BARREL_CAPACITY)
    after=before+captured-overflow
    b.update(litres=after,last_collected_l=captured,last_overflow_l=overflow,last_roof_rain_l=roof,last_uncaptured_l=roof-captured,
             collected_total_l=b['collected_total_l']+captured,overflow_total_l=b['overflow_total_l']+overflow,
             residual_l=after-before-captured+overflow)
    return dict(old,greenhouse=g,rain_barrel=b)
