"""Resident-owned home changes. Private state; no host effects or automatic assignments."""
from copy import deepcopy
import math
from geography import SITES, observe
import creative, domestic, workshop
from home import STRUCTURES

STARTER=[('scarf','#b87850'),('vest','#78886d'),('coat','#657b91'),('hat','#c1a374')]
STYLES={'scarf':.12,'vest':.45,'coat':.85,'hat':.18,'shirt':.40,'apron':.38}

def wardrobe(h):
    return h.get('wardrobe', {'items':[{'id':'garment-'+k,'style':k,'color':c,'name':k,'material':'supplied'} for k,c in STARTER], 'worn':[]})

def windows(s,room):
    """Directional site visibility proxy; no invented animal movements."""
    if room not in ('studio','attic'):return []
    loc=SITES['home:cottage'];survey=observe(s,'home:cottage')
    directions={'north':0,'west':270,'south':180} if room=='studio' else {'north':0}
    result=[]
    for name,bearing in directions.items():
        sites=[]
        for k in survey['visible_sites']:
            if k=='home:cottage':continue
            b=SITES[k];angle=math.degrees(math.atan2(b['x']-loc['x'],b['y']-loc['y']))%360
            if abs((angle-bearing+180)%360-180)<=55:sites.append(k)
        objects=[{'id':o['id'],'name':o['name'],'site':o['site']} for o in s['home'].get('outdoor_objects',[]) if o['site'] in sites]
        result.append({'direction':name,'tick':s['tick'],'light':survey['light'],'rain':survey['rain'],'visible_sites':sites,'objects':objects,'local_species_proxy':survey['conspicuous_local_species'],'note':'Directional site and nearby patch proxy, not individual line-of-sight detections.'})
    return result

def action(db,s,a,q):
    k=q['action'];room=a['room'];building=SITES[a['site']].get('structure');h=deepcopy(s['home']);oid=q.get('id')
    if room not in ('studio','attic','workroom') or building not in ('cottage','workshop'):raise ValueError('Use a non-private indoor room')
    if k=='look_window':
        views=windows(s,room);v=next((v for v in views if v['direction']==q.get('direction')),None)
        if v is None:raise ValueError('Choose an available cottage window')
        return v
    if k in ('wear','remove_garment','sew_garment'):
        w=h['wardrobe']=deepcopy(wardrobe(h))
        if k=='sew_garment':
            if building!='workshop' or room!='workroom':raise ValueError('Use the workshop sewing tools')
            style=q.get('style');material=q.get('material','cotton fabric');c=creative.color(q.get('color'))
            if style not in STYLES or material not in ('cotton fabric','linen fabric'):raise ValueError('Unknown garment style or fabric')
            if len(w['items'])>=100:raise ValueError('Wardrobe capacity reached')
            if not all(any(o['name']==n and o['structure']=='workshop' and o['room']=='workroom' for o in h['objects']) for n in ('sewing machine','fabric scissors','thread spool')):raise ValueError('Sewing tools required')
            fabric=[o for o in h['objects'] if o['name']==material and o['structure']=='workshop' and o['room']=='workroom'];need=round(STYLES[style]*10000)
            def stock(o):return o['state'].get('remaining_cm2',o['state']['length_mm']*o['state']['width_mm']//100)
            if sum(map(stock,fabric))<need:raise ValueError('Not enough fabric; request free supplies')
            for o in fabric:
                take=min(need,stock(o));o['state']['remaining_cm2']=stock(o)-take;need-=take
                if not need:break
            oid='garment-made-'+str(h['domestic']['revision']+1);w['items'].append({'id':oid,'style':style,'color':c,'name':creative.string(q.get('name',style),80),'material':material})
        elif k=='wear':
            o=next((o for o in w['items'] if o['id']==oid),None)
            if not o:raise ValueError('Unknown garment')
            # One item per overlapping body region, but a scarf/hat may accompany any top.
            slot=lambda st:st if st in ('hat','scarf','apron') else 'top'
            w['worn']=[i for i in w['worn'] if slot(next(g['style'] for g in w['items'] if g['id']==i))!=slot(o['style'])]+[oid]
        else:
            if oid not in w['worn']:raise ValueError('Garment is not worn')
            w['worn'].remove(oid)
    elif k=='fabric_supply':
        if building!='workshop':raise ValueError('Use the workshop')
        material=q.get('material');
        if material not in ('cotton fabric','linen fabric'):raise ValueError('Unknown fabric')
        if len(h['objects'])>=1000:raise ValueError('Storage capacity reached')
        oid='fabric-supply-'+str(h['domestic']['revision']+1);h['objects'].append(dict(id=oid,name=material,structure='workshop',room='workroom',zone='storage',movable=True,affordance='material',position=[4,1],rotation=0,state={'length_mm':2000,'width_mm':1100,'remaining_cm2':22000}))
    elif k=='carry_furnishing':
        if building!='cottage':raise ValueError('Use the cottage')
        o=next((o for o in h['objects'] if o['id']==oid and o['structure']=='cottage' and o['room']==room and o['movable'] and not o['state'].get('fabricated')),None)
        if not o:raise ValueError('Choose movable furnishing within reach')
        bag=h.setdefault('carried_furnishings',[])
        if len(bag)>=1:raise ValueError('Place the furnishing you are carrying first')
        h['objects'].remove(o);bag.append(o)
    elif k=='place_furnishing':
        if building!='cottage':raise ValueError('Use the cottage')
        bag=h.setdefault('carried_furnishings',[]);o=next((o for o in bag if o['id']==oid),None)
        if not o:raise ValueError('Not carrying that furnishing')
        zone=q.get('zone');pos=creative.vector(q.get('position'),2,0,8)
        if zone not in STRUCTURES['cottage']['zones'] or domestic._room('cottage',zone)!=room:raise ValueError('Choose a zone in current room')
        rect=next(r['rect'] for lev in STRUCTURES['cottage']['levels'].values() for r in lev if r['id']==room)
        if not(rect[0]<=pos[0]<=rect[0]+rect[2] and rect[1]<=pos[1]<=rect[1]+rect[3]):raise ValueError('Position outside room')
        o.update(room=room,zone=zone,position=pos,rotation=domestic._num(q.get('rotation',0),0,359.999));bag.remove(o);h['objects'].append(o)
    elif k in ('hang_art','remove_art'):
        if building!='cottage':raise ValueError('Use the cottage')
        art=h.setdefault('wall_art',[])
        if k=='hang_art':
            p=creative.get(db,q.get('id'),q.get('project_revision'))
            if p['kind']!='drawing' or p['revision']!=q.get('project_revision'):raise ValueError('Choose a saved drawing revision')
            if len(art)>=24:raise ValueError('Wall display capacity reached')
            oid='wall-art-'+str(h['domestic']['revision']+1);art.append({'id':oid,'room':room,'position':creative.vector(q.get('position'),2,0,1),'drawing':deepcopy(p['data'])})
        else:
            o=next((o for o in art if o['id']==oid and o['room']==room),None)
            if not o:raise ValueError('Artwork not in current room')
            art.remove(o)
    else:raise ValueError('Unknown home action')
    workshop.commit(db,s,h,k,oid);return {'id':oid,'status':k}
