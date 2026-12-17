"""Resident-controlled intellectual tools. SQLite records are private by design.
No host code, network, or public projection. Call inside the world transaction.
"""
import json
import math
import statistics
from collections import defaultdict
import library

ACTIONS = {'library_search','reading_mark','reading_list','commonplace_save',
           'commonplace_list','commonplace_open','commonplace_archive',
           'research_compare','research_series','calculate'}
PRIVATE_ACTIONS = ACTIONS - {'library_search'}


def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS reading_marks (book TEXT PRIMARY KEY, chapter INTEGER NOT NULL, offset INTEGER NOT NULL, tick INTEGER NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS commonplace (id INTEGER PRIMARY KEY AUTOINCREMENT, revision INTEGER NOT NULL, archived INTEGER NOT NULL DEFAULT 0, record TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS commonplace_versions (id INTEGER NOT NULL, revision INTEGER NOT NULL, record TEXT NOT NULL, PRIMARY KEY(id,revision))')


def text(v, limit, required=False):
    if not isinstance(v,str) or len(v)>limit or (required and not v.strip()):
        raise ValueError('Invalid text length')
    return v.strip()


def integer(v, lo=1, hi=2**63-1):
    if type(v)!=int or not lo<=v<=hi:raise ValueError('Invalid integer')
    return v


def get_entry(db, ident, revision=None):
    integer(ident)
    if revision is None:
        r=db.execute('SELECT record FROM commonplace WHERE id=?',(ident,)).fetchone()
    else:
        integer(revision);r=db.execute('SELECT record FROM commonplace_versions WHERE id=? AND revision=?',(ident,revision)).fetchone()
    if not r:raise ValueError('Unknown commonplace entry or revision')
    return json.loads(r[0])


def links(db, raw):
    if not isinstance(raw,list) or len(raw)>16:raise ValueError('At most 16 references')
    result=[]
    for ref in raw:
        if not isinstance(ref,dict):raise ValueError('Invalid reference')
        kind=ref.get('kind')
        if kind=='book':
            b=library.read_book(ref.get('id'));n=integer(ref.get('chapter',0),0,len(b['chapters'])-1)
            result.append({'kind':kind,'id':b['id'],'chapter':n})
        elif kind=='observation':
            i=integer(ref.get('id'))
            if not db.execute('SELECT 1 FROM discovery_observations WHERE id=?',(i,)).fetchone():raise ValueError('Unknown observation')
            result.append({'kind':kind,'id':i})
        elif kind=='entry':
            e=get_entry(db,ref.get('id'),ref.get('revision'))
            result.append({'kind':kind,'id':e['id'],'revision':e['revision']})
        elif kind in ('drawing','writing','music','object'):
            import creative
            i=integer(ref.get('id'));rev=ref.get('revision');p=creative.get(db,i,integer(rev) if rev is not None else None)
            if p['kind']!=kind:raise ValueError('Reference kind mismatch')
            result.append({'kind':kind,'id':i,'revision':p['revision']})
        else:raise ValueError('Unsupported reference kind')
    return result


def page_records(db,q):
    term=text(q.get('query',''),160).casefold();after=integer(q.get('after',0),0);limit=integer(q.get('limit',10),1,20)
    include=q.get('include_archived',False)
    if type(include)!=bool:raise ValueError('Invalid archive filter')
    items=[]
    for (raw,) in db.execute('SELECT record FROM commonplace WHERE id>? AND (archived=0 OR ?=1) ORDER BY id',(after,int(include))):
        e=json.loads(raw)
        if term and term not in ' '.join([e['title'],e['body'],*e['tags']]).casefold():continue
        items.append({k:e[k] for k in ('id','revision','title','tags','updated_tick','archived')})
        if len(items)>limit:break
    more=len(items)>limit;items=items[:limit]
    return {'entries':items,'next_after':items[-1]['id'] if more else None}


def observations(db,ids):
    if not isinstance(ids,list) or not 1<=len(ids)<=200 or any(type(i)!=int or i<1 or i>2**63-1 for i in ids) or len(set(ids))!=len(ids):raise ValueError('Provide 1–200 unique observation IDs')
    rows=[];units=set();instruments=set()
    for i in ids:
        r=db.execute('SELECT record FROM discovery_observations WHERE id=?',(i,)).fetchone()
        if not r:raise ValueError('Unknown observation')
        o=json.loads(r[0]);v=o['reading'].get('value');u=o['reading'].get('unit')
        if type(v) not in (int,float) or not math.isfinite(v):raise ValueError('Numeric readings required')
        units.add(u);instruments.add(o['instrument']);rows.append(dict(id=i,tick=o['tick'],site=o['site'],day=o['day'],value=v))
    if len(units)!=1 or len(instruments)!=1:raise ValueError('Select comparable instruments and units')
    return sorted(rows,key=lambda x:(x['tick'],x['id'])),next(iter(units)),next(iter(instruments))


def summarize(values):
    return {'n':len(values),'mean':statistics.mean(values),'median':statistics.median(values),'min':min(values),'max':max(values),'stdev':statistics.stdev(values) if len(values)>1 else None}


def action(db,s,a,q):
    k=q['action'];tick=s['tick']
    if k=='library_search':return library.search(q.get('query',''),q.get('offset',0),q.get('limit',12),q.get('include_unstocked',False))
    if k=='calculate':
        # Same allowlisted AST evaluator as the workshop. Only caller-supplied numbers.
        import workcode
        variables=q.get('variables',{})
        if not isinstance(variables,dict) or len(variables)>16:raise ValueError('At most 16 numeric variables')
        env={workcode.name(n):workcode.number(v) for n,v in variables.items()}
        env['pi']=math.pi
        expression=q.get('expression')
        return {'expression':expression,'value':workcode.expression(expression,env),'variables':variables}
    if k=='reading_mark':
        b=library.read_book(q.get('book'));n=integer(q.get('chapter',0),0,len(b['chapters'])-1)
        offset=integer(q.get('offset',0),0,len(b['chapters'][n]['text']))
        db.execute('INSERT INTO reading_marks VALUES (?,?,?,?) ON CONFLICT(book) DO UPDATE SET chapter=excluded.chapter,offset=excluded.offset,tick=excluded.tick',(b['id'],n,offset,tick))
        return {'book':b['id'],'chapter':n,'offset':offset,'tick':tick}
    if k=='reading_list':
        offset=integer(q.get('offset',0),0);limit=integer(q.get('limit',10),1,20)
        return {'marks':[dict(book=b,chapter=c,offset=o,tick=t) for b,c,o,t in db.execute('SELECT book,chapter,offset,tick FROM reading_marks ORDER BY tick DESC,book LIMIT ? OFFSET ?',(limit,offset))]}
    if k=='commonplace_list':return page_records(db,q)
    if k=='commonplace_open':
        e=get_entry(db,q.get('id'),q.get('entry_revision'))
        # Return bounded, paged prose to avoid losing long entries in the model adapter.
        offset=integer(q.get('offset',0),0,len(e['body']));body=e['body'];end=min(len(body),offset+3000)
        return dict(e,body=body[offset:end],offset=offset,next_offset=end if end<len(body) else None)
    if k in ('commonplace_save','commonplace_archive'):
        ident=q.get('id');old=get_entry(db,ident) if ident is not None else None
        if old and (type(q.get('entry_revision'))!=int or q['entry_revision']!=old['revision']):raise ValueError('Stale commonplace revision')
        if k=='commonplace_archive':
            if not old or type(q.get('archived'))!=bool:raise ValueError('Existing entry and archive flag required')
            e=dict(old,archived=q['archived'],revision=old['revision']+1,updated_tick=tick)
        else:
            tags=q.get('tags',[])
            if not isinstance(tags,list) or len(tags)>12:raise ValueError('At most 12 tags')
            tags=list(dict.fromkeys(text(t,40,True) for t in tags))
            e={'title':text(q.get('title',''),160),'body':text(q.get('body',''),16000,True),'tags':tags,'links':links(db,q.get('links',[])), 'revision':old['revision']+1 if old else 1,'created_tick':old['created_tick'] if old else tick,'updated_tick':tick,'archived':old['archived'] if old else False,'visibility':'private'}
        if old is None:
            ident=db.execute('INSERT INTO commonplace(revision,archived,record) VALUES (?,?,?)',(1,0,'{}')).lastrowid
        e['id']=ident;raw=json.dumps(e,ensure_ascii=False)
        db.execute('UPDATE commonplace SET revision=?,archived=?,record=? WHERE id=?',(e['revision'],int(e['archived']),raw,ident))
        db.execute('INSERT INTO commonplace_versions VALUES (?,?,?)',(ident,e['revision'],raw))
        return {key:e[key] for key in ('id','revision','title','archived','visibility')}
    if k in ('research_compare','research_series'):
        rows,unit,instrument=observations(db,q.get('observation_ids'))
        if k=='research_series':
            offset=integer(q.get('offset',0),0,len(rows));limit=integer(q.get('limit',20),1,30);end=min(len(rows),offset+limit)
            return {'unit':unit,'instrument':instrument,'series':rows[offset:end],'next_offset':end if end<len(rows) else None,'summary':summarize([r['value'] for r in rows]),'note':'Saved observations only; no interpolation or causal inference.'}
        group=q.get('group_by','site')
        if group not in ('site','day'):raise ValueError('Group by site or world day')
        groups=defaultdict(list)
        for r in rows:groups[r['site'] if group=='site' else str(r['day'])].append(r)
        if len(groups)>30:raise ValueError('Choose fewer groups')
        return {'unit':unit,'instrument':instrument,'group_by':group,'groups':[{'group':g,**summarize([r['value'] for r in rr]),'observation_ids':[r['id'] for r in rr]} for g,rr in sorted(groups.items())],'note':'Descriptive comparison; repeated or spatially dependent readings are not independent replicates.'}
    raise ValueError('Unknown intellectual action')
