"""Public ecological projection: only simulation data, never resident records."""
from collections import Counter
from furnishings import manifest, extra_manifest
from geography import map_data, observe, route

MAP = map_data()
ECO_KEYS = ('tick','day','minute','air_c','rain_mm','habitats','water_budget','environment','biosphere')
# Only original furnishing identifiers and labels are published; no custom creations,
# private rooms, positions, colors, state, food consumption or personal possessions.
BASE = {o['id']: (o['structure'],o['name']) for o in manifest()+extra_manifest()
        if o['room'] not in ('bath','linen') and o['zone'] not in ('bath','linen','bed','desk')}

def ecology(s):
    out={k:s[k] for k in ECO_KEYS}
    out['biosphere']={k:s['biosphere'][k] for k in ('organisms','seeds','nutrients','litter','last_daily_tick','events','daily','fungal_links','bird_sightings','season')}
    out['biosphere']['deadwood']=s['biosphere'].get('deadwood',[])
    return out

def inventory(s):
    counts=Counter(BASE[o['id']] for o in s['home']['objects'] if o['id'] in BASE)
    return {'items':[{'category':k,'name':n,'count':v} for (k,n),v in sorted(counts.items())],
            'note':'Shared household and workshop supplies. Categories reflect the original furnishing catalog, not current locations. Personal and custom items are excluded.'}
