"""Illustrative physical ecology and sky. No external data or model dependencies.
All water is held in the existing habitat stores. Soil layers partition those stores;
oxygen and nutrients are proxies, not a calibrated biogeochemical mass balance.
"""
import math

YEAR=120
LATITUDE=42.0
LUNATION=29.53059
# Fictional stars, fixed on a celestial sphere, not an Earth ephemeris.
STARS=[('Aster',12,35),('Lumen',65,-8),('Vesper',108,48),('Nacre',160,14),
       ('Iris',210,65),('Rill',245,-16),('Sable',288,22),('Fenn',330,5),
       ('Mica',38,12),('Reed',135,-25),('Glimmer',270,42),('Flint',350,70)]

def clip(x,lo=0.,hi=1.): return max(lo,min(hi,x))

def horizontal(dec,hour):
    phi=math.radians(LATITUDE); d=math.radians(dec); h=math.radians(hour)
    altitude=math.asin(clip(math.sin(phi)*math.sin(d)+math.cos(phi)*math.cos(d)*math.cos(h),-1,1))
    az=math.atan2(-math.sin(h)*math.cos(d),math.sin(d)*math.cos(phi)-math.cos(d)*math.sin(phi)*math.cos(h))
    return {'altitude':math.degrees(altitude),'azimuth':math.degrees(az)%360}

def sky(day,minute):
    year_phase=(day-1+minute/1440)/YEAR
    decl=23.44*math.sin(2*math.pi*year_phase)
    hour=360*(minute/1440-.5)
    sun=horizontal(decl,hour)
    angle=math.acos(clip(-math.tan(math.radians(LATITUDE))*math.tan(math.radians(decl)),-1,1))
    daylight=1440*angle/math.pi
    phase=((day-1+minute/1440)/LUNATION)%1
    # Approximate lunar orbit: phase controls elongation, declination varies cyclically.
    moon=horizontal(18*math.sin(2*math.pi*(year_phase+phase)),hour-360*phase)
    moon.update(phase=phase,illuminated=(1-math.cos(2*math.pi*phase))/2)
    names=('new','waxing crescent','first quarter','waxing gibbous','full','waning gibbous','last quarter','waning crescent')
    moon['name']=names[int(phase*8+.5)%8]
    sidereal=(minute/1440*360+year_phase*360)%360
    stars=[]
    if sun['altitude'] < -6:
        for name,ra,d in STARS:
            loc=horizontal(d,sidereal-ra)
            if loc['altitude']>0: stars.append(dict(name=name,**loc))
    return dict(sun=sun,moon=moon,stars=stars,daylight_minutes=daylight,
                sunrise=720-daylight/2,sunset=720+daylight/2,declination=decl,
                season_index=math.sin(2*math.pi*year_phase),latitude=LATITUDE)

def canopy(b):
    mass=sum(o['mass'] for o in b.get('organisms',[]) if o['species']=='oak' and o['habitat']=='woodland')
    return clip(mass/5.04)

def initial_environment(s,capacities):
    soil={}
    for h,cap in capacities.items():
        if h=='pond': continue
        water=s['habitats'][h]['water']; top=min(cap*.35,water*.35)
        soil[h]=dict(top_water=top,sub_water=water-top,organic=clip(s['biosphere']['litter'][h]/8),available_nutrients=s['biosphere']['nutrients'][h])
    return dict(version=1,initialized_tick=s['tick'],sky=sky(s['day'],s['minute']),
                canopy=canopy(s.get('biosphere',{})),soil=soil,
                aquatic={h:dict(oxygen=8.,algae=.12,nutrients=.18,clarity=.85,stress=0.) for h in ('wetland','pond')},
                pollinators=dict(nests={h:nest_capacity(h,s['biosphere']['organisms']) for h in soil},nectar_produced=0.,nectar_used=0.,visits=0),
                dormant_plants=0)

def soil_partition(previous,water,cap):
    """Partition current water after hydrological fluxes; lower-layer exchange lags.
    No independent water is added. Wetting enters the upper layer first; drying
    consumes upper water first. Percolation relaxes toward proportional storage.
    """
    topcap=cap*.35; subcap=cap-topcap
    top=previous['top_water']; sub=previous['sub_water']; delta=water-top-sub
    if delta>=0: top+=delta
    else:
        take=min(top,-delta); top-=take; sub-=(-delta-take)
    # Overflow and slow gravity redistribution; preserve the habitat total.
    if top>topcap: sub+=top-topcap; top=topcap
    if sub>subcap: top+=sub-subcap; sub=subcap
    exchange=(top-water*.35)*.045
    top=clip(top-exchange,max(0.,water-subcap),min(topcap,water))
    return top,water-top

def aquatic_step(previous, light, temp, water_fraction, incoming, nutrient_index, litter):
    # Concentration proxies (oxygen in illustrative mg/L). Incoming runoff enriches;
    # photosynthesis and respiration act in opposite directions over the day.
    dilution=clip(incoming/100)
    n=clip(previous['nutrients']*(1-.006-dilution*.15)+incoming*.002*nutrient_index + .0005*clip(litter/8))
    a=previous['algae']; a=clip(a+.025*light*n*(1-a)*clip((temp+2)/22)-.003*a)
    saturation=clip(14.6-.31*temp+.003*temp*temp,4,15)
    oxygen=clip(previous['oxygen']+.035*(saturation-previous['oxygen']) + .16*light*a-.055*a-.025*clip(litter/8),0,16)
    stress=clip((4-oxygen)/4 + max(0,.25-water_fraction)*2)
    return dict(oxygen=oxygen,algae=a,nutrients=n,clarity=clip(1-.75*a-.15*n),stress=stress)

def update_environment(s,old,capacities):
    env=old['environment']; b=s['biosphere']; water=s['water_budget']
    env['sky']=sky(s['day'],s['minute']); env['canopy']=canopy(b)
    for h,v in env['soil'].items():
        top,sub=soil_partition(v,s['habitats'][h]['water'],capacities[h])
        v.update(top_water=top,sub_water=sub,organic=clip(b['litter'][h]/8),available_nutrients=b['nutrients'][h])
    for h in ('wetland','pond'):
        v=s['habitats'][h]
        incoming=sum(x for k,x in water['transfers'].items() if k.endswith('_'+h))
        sources=[(k.split('_')[0],x) for k,x in water['transfers'].items() if k.endswith('_'+h)]
        n=sum(b['nutrients'][k]*x for k,x in sources)/incoming if incoming>0 else b['nutrients'][h]
        env['aquatic'][h]=aquatic_step(env['aquatic'][h],v['light'],v['temperature'],v['water']/capacities[h],incoming,n,b['litter'][h])
    s['environment']=env

def nest_capacity(h,organisms):
    """Finite nesting niches: canopy cavities, bare ground, compost or reed edges."""
    cover=sum(o['mass'] for o in organisms if o['habitat']==h and o['guild']=='plant')
    return min(4,1+int(cover/2))

def dormant(o,day,temperature):
    if o['guild']!='plant' or o['species']=='pondweed': return False
    return (day-1)%YEAR>=90 or temperature<3
