"""Read-only field notebook. Generic model taxa, never resident or home data."""
import json
import sqlite3
from collections import Counter
from pathlib import Path
from biosphere import SPECIES
from spatial import stage
import storage

# The model uses common-name groups rather than verified species-level taxonomy.
# General natural history and the simulation's behavior are deliberately separate.
NOTES = {
 'oak': ('Oak','Quercus (oaks)','A spreading crown, lobed leaves and acorns. Mature oaks provide cover and food for many woodland organisms.','Long-lived woodland plant; contributes to canopy shade and litter.'),
 'fern': ('Fern','Ferns','Fronds unfurl from coiled young shoots. Ferns reproduce by spores rather than flowers or seeds.','A shade-associated plant in woodland and wetland; the model uses a simplified propagule bank.'),
 'bluestem': ('Bluestem','Bluestem grasses','Upright grasses with narrow blades and branching seed heads. Their roots and standing stems provide habitat and cover.','Meadow and garden grass; contributes plant biomass and litter.'),
 'clover': ('Clover','Trifolium (clovers)','Rounded clusters of small flowers rise above characteristic three-part leaves. Insects visit the flowers for nectar and pollen.','Flower visits support local reproduction; flowering varies by season.'),
 'goldenrod': ('Goldenrod','Solidago (goldenrods)','Many small yellow flower heads form branching sprays. They are an important late-season nectar and pollen resource.','Flowering meadow and garden plant; pollination matters for its reproduction.'),
 'sedge': ('Sedge','Sedges','Grasslike leaves and clustered seed heads; many sedges thrive in moist soils and along water margins.','A wetland plant adapted to high moisture.'),
 'pondweed': ('Pondweed','Pondweeds','Aquatic plants with submerged or floating leaves; forms vary widely among species.','A pond plant that contributes living biomass in the aquatic habitat.'),
 'oyster_fungus': ('Oyster fungus','Pleurotus (oyster fungi)','Overlapping fan-shaped fruiting bodies often grow from wood. The hidden mycelium breaks down organic material.','Decomposer colonies recycle litter; nearby colonies can exchange modeled energy.'),
 'bumblebee': ('Bumblebee','Bombus (bumblebees)','A stout, fuzzy bee with pollen-carrying hairs. Flower visits transfer pollen while supplying food.','Pollinator with egg, larva, pupa and adult stages; nesting opportunities constrain reproduction.'),
 'grasshopper': ('Grasshopper','Grasshoppers','Long hind legs propel the insect in jumps; young nymphs resemble smaller adults and develop through molts.','Herbivore with egg, nymph and adult stages; feeds on plant biomass.'),
 'earthworm': ('Earthworm','Earthworms','A segmented body moves through moist soil. Many earthworms process organic matter and influence soil structure.','Detritivore that consumes litter and participates in decomposition.'),
 'field_mouse': ('Field mouse','Small field-dwelling mice','Small rodents use ground cover for shelter. Diet varies among species and may include seeds and other plant material.','Herbivore in woodland, meadow and garden; its food supply and energy affect survival.'),
 'dragonfly': ('Dragonfly','Anisoptera (dragonflies)','Two pairs of long veined wings and large eyes help adults hunt flying insects. Immature stages develop in water.','Predator with egg, aquatic nymph and adult stages; reproduction occurs in aquatic habitats.'),
 'frog': ('Frog','Frogs','Moist-skinned amphibians with strong hind legs. Many begin life as aquatic tadpoles and later feed on small animals.','Wetland and pond predator; the model uses juvenile and adult stages rather than a detailed tadpole lifecycle.'),
 'snail': ('Snail','Aquatic snails','A muscular foot and usually a coiled shell. Many freshwater snails graze algae or other plant material.','Aquatic herbivore, found in the pond and wetland.'),
 'robin': ('Robin','Robins (model group)','Robins are familiar perching birds; the name covers distinct groups in different regions.','Seasonal bird with nestling, fledgling and adult stages; visits habitats in search of food.'),
 'finch': ('Finch','Finches','Often small perching birds with stout seed-cracking bills; plumage and food preferences vary.','A woodland, meadow and garden bird with modeled feeding and breeding.'),
 'wren': ('Wren','Wrens','Small, often brown perching birds, frequently seen with a cocked tail. Many forage for insects in dense cover.','A woodland, garden and wetland bird with modeled development and seasonal reproduction.'),
}
PLATE_PATHS = frozenset(f"/species-plates/{k}{suffix}" for k in NOTES for suffix in (".svg","-study.webp"))
DAYS = 120

def organism(o):
    keys=('id','species','habitat','patch','age','stage','parent_id','born_tick','introduced_tick','flowering','dormant','mass','energy')
    return {k:o[k] for k in keys if k in o}

def notebook(path, species=None):
    if species is not None and species not in SPECIES: raise ValueError('Unknown species')
    conn=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,timeout=5)
    try:
        conn.execute('PRAGMA query_only=ON');conn.execute('BEGIN')
        return notebook_db(conn,species)
    finally:conn.close()

def notebook_db(conn,species=None):
    if species is not None and species not in SPECIES: raise ValueError('Unknown species')
    latest=conn.execute("SELECT tick,json_extract(state,'$.day'),json_extract(state,'$.minute'),json_extract(state,'$.biosphere') FROM snapshots ORDER BY tick DESC LIMIT 1").fetchone()
    if not latest or latest[3] is None: raise ValueError('No ecological records yet')
    tick,day,minute,raw=latest;b=json.loads(raw);
    actions=conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ecological_actions'").fetchone()
    if actions:
        row=conn.execute('SELECT state FROM ecological_actions WHERE tick=? ORDER BY seq DESC LIMIT 1',(tick,)).fetchone()
        if row:b=json.loads(row[0])['biosphere']
    living=b.get('organisms',[]);counts=Counter(o['species'] for o in living)
    catalog=[]
    for key,(title,taxon,natural,model) in NOTES.items():
        guild,homes,_,maturity,_,_=SPECIES[key]
        stages=list(dict.fromkeys(stage(key,a,maturity) for a in range(maturity+1)))
        catalog.append(dict(key=key,title=title,taxon=taxon,natural=natural,model=model,guild=guild,habitats=list(homes),stages=stages,count=counts[key]))
    result=dict(tick=tick,day=day,season=b.get('season'),catalog=catalog)
    if species is None:return result
    # Sample only stored daily boundaries. Older pre-biosphere snapshots are skipped;
    # do not reconstruct missing history, deaths, or parentage.
    boundary=tick-minute//15
    lower=max(0,boundary-DAYS*96)
    ticks=sorted(set([tick]+[t for t in range(boundary,lower-1,-96) if t>=0]+([0] if lower==0 else [])))
    rows=storage.selected(conn,ticks)
    records={};events=[];seen=set();series=[];sample_ticks=[]
    for st,raw in rows:
        sample=json.loads(raw);z=sample.get('biosphere');d=sample.get('day')
        if z is None:continue
        sample_ticks.append(st)
        if actions:
            row=conn.execute('SELECT state FROM ecological_actions WHERE tick=? ORDER BY seq DESC LIMIT 1',(st,)).fetchone()
            if row:z=json.loads(row[0])['biosphere']
        here=[o for o in z.get('organisms',[]) if o.get('species')==species]
        series.append(dict(tick=st,day=d,count=len(here)))
        for o in here:
            oid=o['id'];r=records.setdefault(oid,dict(id=oid,first=st,last=st,observations=[],events=[]))
            r['last']=st;r['latest']=organism(o)
            obs=dict(tick=st,day=d,habitat=o.get('habitat'),patch=o.get('patch'),age=o.get('age'),stage=o.get('stage'))
            # Store first observation and actual habitat/patch/stage changes, not 120 identical rows.
            if not r['observations'] or any(obs[k]!=r['observations'][-1][k] for k in ('habitat','patch','stage')):r['observations'].append(obs)
        et=z.get('last_daily_tick')
        if et is None:continue
        for e in z.get('events',[]):
            if e.get('species')!=species:continue
            sig=(et,json.dumps(e,sort_keys=True))
            if sig in seen:continue
            seen.add(sig);evt={k:e[k] for k in ('kind','id','species','habitat','stage','reason','parent_id') if k in e};evt['tick']=et;events.append(evt)
    if actions:
        for et,raw in conn.execute('SELECT tick,event FROM ecological_actions WHERE tick>=? ORDER BY seq',(lower,)):
            e=json.loads(raw)
            if e.get('species')==species:events.append(dict(e,tick=et))
    # Some events may be the only surviving evidence of an individual.
    for e in events:
        if 'id' not in e:continue
        r=records.setdefault(e['id'],dict(id=e['id'],first=e['tick'],last=e['tick'],observations=[],events=[]))
        r['events'].append(e)
    active={o['id'] for o in living if o['species']==species}
    for r in records.values():
        r['status']='living' if r['id'] in active else 'died' if any(e['kind']=='death' for e in r['events']) else 'not in current census'
        parent=r.get('latest',{}).get('parent_id')
        if parent is None:parent=next((e.get('parent_id') for e in r['events'] if e.get('parent_id') is not None),None)
        r['parent_id']=parent
    for r in records.values():r['children']=[c['id'] for c in records.values() if c['parent_id']==r['id']]
    current=[organism(o) for o in living if o['species']==species]
    result['profile']=dict(key=species,current=current,records=sorted(records.values(),key=lambda r:(r['status']!='living',r['id'])),events=sorted(events,key=lambda e:e['tick'],reverse=True),series=series,first_tick=min(sample_ticks,default=tick),last_tick=tick,window_days=DAYS,links=[l for l in b.get('fungal_links',[]) if l.get('a') in active or l.get('b') in active] if species=='oyster_fungus' else [])
    return result
