"""Local, read-only architectural projection. Never serves journals or private rooms."""
from home import STRUCTURES
from library import catalog
import resident
import re
import home_life
import self_form
from geography import map_data
from functools import lru_cache
from collections import Counter

@lru_cache(maxsize=1)
def window_map():
    m=map_data()
    return {k:m[k] for k in ('version','grid','sites','habitats','cell_m')}

def window_landscape(s):
    plants=Counter(o['species'] for o in s['biosphere']['organisms'] if o['guild']=='plant' and o['habitat']=='woodland')
    sky=s['environment']['sky']['sun']
    return {'map':window_map(),'canopy':s['environment']['canopy'],'oak_count':plants['oak'],'fern_count':plants['fern'],'sun':{k:sky[k] for k in ('altitude','azimuth')}}

# Named furniture, not arbitrary creative objects or contents of containers.
MODELS={'fireplace':'hearth','soft armchair':'chair','side table':'table','reading lamp':'lamp','bookshelf':'shelf','bed':'bed','bedside table':'table','bedside lamp':'lamp','clothing chest':'chest','writing desk':'desk','desk chair':'woodchair','stove':'stove','sink':'sink','cupboard':'cupboard','worktop':'counter','overhead light':'pendant','dining table':'dining','dining chair':'woodchair','entry bench':'bench','living room rug':'rug','doormat':'mat','Refrigerator':'fridge','Freezer':'freezer','firewood basket':'basket','storage trunk':'chest','entry light':'pendant'}
HEX=re.compile(r'^#[0-9a-fA-F]{6}$')
def color(v):return v if isinstance(v,str) and HEX.fullmatch(v) else None

def project(world):
    with world.connect() as db:
        db.execute('BEGIN');s=world._current(db);a=resident.load(db)
        if a and (a['room'] in ('bath','linen') or a['activity']=='private'):return {'available':False}
        return project_state(s,a,library_count=len(catalog()))

def project_state(s,a,*,library_count):
    """Render the supplied state only; caller specifies the shelf count."""
    if a and (a['room'] in ('bath','linen') or a['activity']=='private'):
        return {'available':False}
    h=s['home'];d=h['domestic'];items=[]
    for o in h['objects']:
        if o['structure']!='cottage' or o['room'] not in ('studio','attic'):continue
        if o['state'].get('fabricated'):
            items.append({'id':o['id'],'name':o['name'],'room':o['room'],'model':'crafted','position':o['position'],'rotation':o['rotation'],'parts':o['state']['parts'],'color':None,'on':False});continue
        if o['name'] not in MODELS:continue
        items.append({'id':o['id'],'name':o['name'],'room':o['room'],'model':MODELS[o['name']], 'position':o['position'],'rotation':o['rotation'],'color':color(o['state'].get('color')),'on':o['state'].get('on') is True})
    # Small belongings are not exposed. Textiles only affect the furniture when in its room.
    textiles={r:{n:sum(o['structure']=='cottage' and o['room']==r and o['name']==n for o in h['objects']) for n in ('quilt','pillow','throw blanket')} for r in ('studio','attic')}
    # Only displayable activity categories, never a private project title or text.
    actor=None
    if a and not a['travel'] and a['site']=='home:cottage' and a['room'] in ('studio','attic'):
        activity=a['activity']
        kind=(a.get('work') or {}).get('kind')
        actor={'room':a['room'],'activity':activity if activity in ('reading','resting','working','idle','sleeping','sitting','standing','cooking','eating') else 'idle','writing':activity=='working' and kind=='writing'}
        if activity in ('sitting','standing','sleeping'):actor['place']=a.get('pose_place')
        actor['form']=self_form.projection(a,s['tick'])
    sky=s['environment']['sky'];return {'available':True,'actor':actor,'day':s['day'],'minute':s['minute'],'rain':s['rain_mm']>0,'season':s['biosphere']['season'],'sun_altitude':sky['sun']['altitude'],'sun_azimuth':sky['sun']['azimuth'],'daylight':h['indoors']['cottage']['daylight'],'temperature_c':h['indoors']['cottage']['temperature_c'],'items':items,'wardrobe':[g for g in home_life.wardrobe(h)['items'] if g['id'] in home_life.wardrobe(h)['worn']], 'wall_art':h.get('wall_art',[]),'window_landscape':window_landscape(s),'windows':{r:home_life.windows(s,r) for r in ('studio','attic')},'library_count':library_count,'textiles':textiles,'finishes':{k:color(d['finishes'].get(k)) for k in ('studio','attic')},'rooms':{r['id']:r['rect'] for level in STRUCTURES['cottage']['levels'].values() for r in level if r['id'] in ('studio','attic')}}
