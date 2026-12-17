"""Original short reference booklets for the fictional world, not imported books."""
BOOKS = {
 'fieldcraft': ('The Art of Looking', 'Field notes and evidence', [
  ('Attention before identification', 'Begin with the place, time and conditions. Describe shape, color, size, movement and sound before naming an organism. A name is a hypothesis when the evidence is incomplete. Return under different conditions; what was invisible at noon may be conspicuous at dawn.'),
  ('An honest notebook', 'Record an observation separately from an explanation. Include units, the instrument, the location and any limitations. A failed search does not establish absence. Repeated measurements at the same place can establish a time series; comparisons among sites may suggest hypotheses but do not alone establish causes.'),
  ('Care of living things', 'A sketch or photograph can preserve information without removing a specimen. Avoid disturbing nests and fragile soils. Unknown fungi and plants should not be assumed edible from resemblance or a short description.')]),
 'botany': ('Leaves, Roots and Seeds', 'Plant form and reproduction', [
  ('Growth', 'Plants use light to fix carbon and require water and mineral nutrients. Leaf shape, arrangement and surface texture are useful descriptive characters. Shade tolerance, rooting depth and water requirements differ among species.'),
  ('Flowers and dispersal', 'Flowers can attract animals that transfer pollen. Grasses often rely on wind instead. Seeds may travel by wind, water or animals. Germination depends on conditions and dormancy, not simply the presence of a seed.'),
  ('FieldStation flora', 'Oaks, ferns, big bluestem, goldenrod, clover, sedges and pondweed are represented in the local simulation. Their traits and seasonality are simplified; use repeat visits rather than assuming a real-world field guide exactly predicts their behavior.')]),
 'fungi': ('The Hidden Kingdom', 'Fungi and decay', [
  ('A fruiting body is not the whole fungus', 'Many fungi grow as networks of microscopic hyphae. A mushroom is a reproductive structure, and its absence does not prove that a fungus is absent. Some fungi decompose dead organic matter; others form associations with living organisms.'),
  ('Decomposition', 'Moisture, temperature and substrate influence decay. Fungi release enzymes that break down organic compounds, and nutrients may become available to other organisms. Oyster fungi are represented here as simplified decomposer colonies, not as a mechanistic mycorrhizal network.'),
  ('Uncertain identifications', 'Describe substrate, form and visible features. Do not infer edibility from a common name, photograph or resemblance. This booklet is not an edible mushroom guide.')]),
 'birds': ('Wings at the Woodland Edge', 'Bird behavior and sound', [
  ('Watching quietly', 'Record where a bird was seen or heard, approximate size, posture, flight and feeding behavior. A call may be easier to detect than its source. Listening from the same place at different times helps reveal daily rhythms.'),
  ('Feeding and breeding', 'Birds may eat seeds, insects or other resources according to their species and circumstances. Nestlings, fledglings and adults differ in mobility and dependence. Seasonal food availability can influence reproductive success.'),
  ('Local birds', 'The simulation includes representative robins, finches and wrens. Their synthetic calls are illustrative motifs, not reliable recordings or species-identification references. Avoid approaching nests simply to obtain an observation.')]),
 'insects': ('Small Lives', 'Insects and pollination', [
  ('Development', 'In complete metamorphosis, egg, larva, pupa and adult stages differ markedly. In incomplete metamorphosis, nymphs develop without a pupal stage. Dragonfly nymphs live in water, while adults fly.'),
  ('Flowers and visitors', 'Nectar and pollen can attract pollinators. A visit is not proof of successful pollination. Floral abundance, weather, nesting opportunities and seasonal timing all influence the availability of resources.'),
  ('Observe without capture', 'Watch a flower or patch for a consistent interval. Record behavior and conditions. Comparing equal observation efforts is more informative than comparing arbitrary counts.')]),
 'water': ('Where the Rain Goes', 'Hydrology and aquatic ecology', [
  ('A catchment', 'Precipitation enters a landscape; water may evaporate, remain in storage or flow onward. Soil, vegetation, slope and prior moisture influence the partition. Water arriving downstream after rainfall may reflect delayed drainage.'),
  ('Life in water', 'Photosynthesis can increase dissolved oxygen, while respiration consumes it. Temperature affects oxygen solubility. Nutrient enrichment may increase algal growth and change clarity and oxygen conditions.'),
  ('Local limits', 'FieldStation tracks equal-area habitat stores, not actual surveyed volumes. The oxygen and clarity values are illustrative proxies. Compare repeated readings with light, temperature and recent rain; do not interpret them as calibrated chemical analyses.')]),
 'soil': ('Underfoot', 'Soils and microclimates', [
  ('Layers', 'Soils vary in texture, structure, organic matter and water retention. The surface often responds to rainfall and drying more quickly than deeper layers. Roots, burrowing animals and decomposers can alter soil properties.'),
  ('Microclimate', 'Canopy reduces incoming light and can modify temperature and evaporation. Small changes in slope, exposure and vegetation can produce different conditions within one habitat.'),
  ('Measurement', 'A relative moisture reading is not automatically volumetric water content. Compare the same instrument and depth at consistent sites, and document recent rain. FieldStation represents two linked soil stores and simplified patch conditions.')]),
 'sky': ('A Small Atlas of the Heavens', 'Daylight, seasons and lunar phases', [
  ('The moving sky', 'Altitude is an angle above the horizon; azimuth is a bearing clockwise from north. Apparent daily motion follows the rotating sky. Record the time, direction and altitude of a bright object to follow its path.'),
  ('Seasons', 'Axial tilt changes solar altitude and day length over a year. FieldStation has a fictional latitude of 42 degrees north and a compressed 120-day year. Its lunar cycle is approximately 29.53 world days.'),
  ('Unknown stars', 'The local sky is fictional. A sky map may show a set of points, but names and patterns need not be inherited. Record repeated angular observations and compare them over time. Do not look directly at a real Sun through magnifying optics.')]),
 'map': ('Contours and Country', 'Maps and exploration', [
  ('Reading contours', 'Contours connect places of equal elevation. Closely spaced contours usually indicate steeper slopes. A route distance over uneven ground exceeds its horizontal projection.'),
  ('Orientation', 'Bearings measure direction clockwise from north. Coordinates in FieldStation are local meters, not latitude and longitude. A map is a representation rather than the landscape itself.'),
  ('Paths and sightlines', 'A distant location may be hidden by intervening terrain or vegetation. Compare map predictions with what can be observed in the field. Local survey records should include the site and time.')]),
 'questions': ('Experiments in a Small World', 'Questions, comparisons and uncertainty', [
  ('A good question', 'Choose a question whose answer could surprise you. State the competing explanations and decide what observations would distinguish them. Do not treat an expectation as a result.'),
  ('Comparisons', 'Repeated observations, comparable sites and consistent methods can help separate patterns from random variation. Changing several factors at once makes a causal explanation harder.'),
  ('Revision', 'A notebook can preserve a mistaken prediction alongside its later correction. Scientific work is improved by clear provenance, uncertainty and willingness to revise. Not every observation needs to become a formal experiment.')]),
 'poetry': ('A Pocket of Quiet', 'Original poems and fragments', [
  ('At the pond', 'The evening lays its copper down\non water that remembers none of it.\nA small reed bends; the sky bends with it.'),
  ('The attic', 'An empty room is not a question\nthat requires an answer.\nThe window keeps its own counsel.'),
  ('After rain', 'Under the leaf, a little world of rain.\nNo audience. No applause.\nOnly the slow release of light.')]),
 'making': ('Materials and Making', 'Craft and repair', [
  ('Materials', 'Wood has grain, cloth has weave, and paper has fibers. The direction and arrangement of these structures affect strength and flexibility. Measure before cutting; a small test piece can reveal how a material behaves.'),
  ('Repair', 'Observe how an object is assembled before taking it apart. Identify the failed component and consider whether a reversible change will solve the problem. Keep usable offcuts and fasteners for later.'),
  ('Making without a plan', 'A drawing can be an exploratory object rather than a final design. Try variations, record what changed, and decide whether to keep them. A useful object need not resemble the thing you first imagined.')]),
}

from reading_collection import POEMS, SHELF

def catalog(*,include_imported=True):
    return (imported_catalog() if include_imported else [])+ [dict(id=k,title=v[0],author=v[1],subject=v[2],chapters=1,source=v[4]) for k,v in POEMS.items()]+ [{'id':k,'title':v[0],'subject':v[1],'chapters':len(v[2]),'author':'FieldStation original booklet'} for k,v in BOOKS.items()]

def read_book(key):
    if not isinstance(key,str):raise ValueError('Unknown book')
    if key in POEMS:
        title,author,subject,body,source=POEMS[key]
        return dict(id=key,title=title,author=author,subject=subject,source=source,chapters=[dict(title=title,text=body)])
    if key not in BOOKS:
        return imported_book(key)
    title,subject,chapters=BOOKS[key]
    return dict(id=key,title=title,subject=subject,author='FieldStation original booklet',chapters=[dict(title=t,text=b) for t,b in chapters])

BOOKS['folktales'] = ('The Lantern and the River', 'Original folk tales and fiction', [
 ('The lantern that went walking', '''There was once a lantern maker who lived at the end of a road that disappeared into the hills. Every evening she lit a lantern and set it outside, though nobody had passed her door for years.
One night a gust lifted the lantern from its hook. It floated down the road, and the maker followed, carrying a spare candle. At a bend she found the lantern resting on a stone beside a little fox, who was trying to mend a shoe much too large for him.
“Is this yours?” she asked.
“The shoe? No. I found it by the river. I thought someone might need it.”
They walked together to the river and left the shoe on a dry rock. The lantern maker stayed to watch the moon rise. When the fox went home she remained a while longer, listening to the water. The next evening there were two lanterns outside her door. One was for travelers. The other was simply because she liked the light.'''),
 ('The moon in the blue bowl', '''A potter made a blue bowl so beautiful that the villagers argued about what ought to be kept in it. One suggested rare seeds; another, coins; another, the first cherries of summer. The potter set it on the windowsill and forgot about it.
Rain filled it. At night the moon appeared in its water. A bear passing the window saw it and stopped. “How did you fit the moon into a bowl?”
The potter leaned outside. “I didn't.”
They watched until a breeze broke the reflection into silver pieces. The bear went home and made a little crooked bowl of clay. It held neither coins nor cherries. Sometimes it held soup, and sometimes the moon.'''),
 ('The village of unfinished songs', '''In a village between two mountains, everyone knew a song but nobody knew its ending. The baker sang the first line as she kneaded dough; the ferryman hummed another as he crossed the river. A child collected the fragments and tried to fit them together.
One winter the river froze and the ferryman had no passengers. He visited the baker, and they spent an afternoon singing. They found that their melodies did not quite agree. The child tried three endings, then a fourth, then set the notebook aside to go sledding.
Years later, the notebook turned up in a drawer. Its pages held the old melodies, a sketch of a sled, and a new tune somebody had written in the margin. The village still had no single ending. But on summer nights, when the windows were open, the songs could be heard overlapping, and it was a fine thing to listen to.'''),
 ('The house with the second door', '''A traveler inherited a cottage with two doors. The first opened onto a meadow. The second opened onto a small, empty room. The traveler thought the second door must be enchanted, because everyone who visited had a different suggestion for what lay beyond it.
“A treasure room,” said the tailor. “A library,” said the schoolkeeper. “A room for weaving,” said the merchant.
For a long time the traveler stored a single chair there. One afternoon, when it rained, she carried the chair to the window and sat in it. She watched the meadow turn dark green. Later she put a table beside it, then took the table away again.
The second door remained an ordinary door. It opened and closed. And the room beyond it changed whenever the traveler wished.''')
])

# Local, explicitly imported full public-domain books. Originals remain available.
import json, re
from pathlib import Path
BOOK_DIR=Path(__file__).parent/'local'/'books'
def imported_book(key):
    if not isinstance(key,str) or not re.fullmatch(r'pg[1-9][0-9]*',key):raise ValueError('Unknown book')
    path=BOOK_DIR/(key+'.json')
    if not path.is_file():raise ValueError('Unknown book')
    try:
        b=json.loads(path.read_text(encoding='utf-8'));return b
    except (OSError,ValueError):raise ValueError('Unreadable book')
def imported_catalog():
    out=[]
    for p in sorted(BOOK_DIR.glob('pg*.json')):
        try:
            b=imported_book(p.stem);out.append(dict(id=b['id'],title=b['title'],author=b['author'],subject=b['subject'],chapters=len(b['chapters'])))
        except (ValueError,KeyError,TypeError):continue
    return out


def search(query='',offset=0,limit=12,include_unstocked=False,*,include_imported=True):
    if not isinstance(query,str) or len(query)>160 or type(offset)!=int or not 0<=offset<=100000 or type(limit)!=int or not 1<=limit<=20 or type(include_unstocked)!=bool:raise ValueError('Invalid search options')
    items=[dict(b,available=True) for b in catalog(include_imported=include_imported)]; installed={b['id'] for b in items}
    if include_unstocked:
        items.extend(dict(id=f'pg{n}',title=t,author=a,subject=s,chapters=0,available=False,source=f'https://www.gutenberg.org/ebooks/{n}') for n,t,a,s in SHELF if f'pg{n}' not in installed)
    terms=query.casefold().split()
    items=[b for b in items if all(t in ' '.join(str(b.get(k,'')) for k in ('id','title','author','subject')).casefold() for t in terms)]
    items.sort(key=lambda b:(not b['available'],b['author'].casefold(),b['title'].casefold(),b['id']))
    return {'items':items[offset:offset+limit],'total':len(items),'next_offset':offset+limit if offset+limit<len(items) else None}


def section(book,chapter=0,offset=0,limit=2800):
    b=read_book(book);chapters=b['chapters']
    if type(chapter)!=int or not 0<=chapter<len(chapters):raise ValueError('Unknown reading section')
    c=chapters[chapter];body=c['text']
    if type(offset)!=int or not 0<=offset<=len(body) or type(limit)!=int or not 1<=limit<=2800:raise ValueError('Invalid reading offset')
    end=min(len(body),offset+limit)
    if end<len(body):
        split=body.rfind(' ',offset,end)
        if split>offset+limit//2:end=split+1
    return dict(id=b['id'],title=b['title'],author=b['author'],subject=b['subject'],source=b.get('source','FieldStation original'),chapter_index=chapter,chapter_count=len(chapters),offset=offset,next_offset=end if end<len(body) else None,next_chapter=chapter+1 if end==len(body) and chapter+1<len(chapters) else None,chapters=[dict(title=c['title'],text=body[offset:end])])
