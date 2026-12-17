"""Private resident-authored continuity records, distinct from observations/actions.

Tables are additive; old memory IDs and their original provenance are untouched.
No automatic personality summary, goal list, or inferred preferences.
"""
import json
import re
import heapq
from intellectual import integer, text

ACTIONS = {'self_save', 'self_open', 'self_search', 'self_restore', 'self_archive', 'memory_open'}
KINDS = {
    'autobiography': {'current', 'set_aside'},
    'belief': {'held', 'uncertain', 'withdrawn'},
    'interest': {'current', 'set_aside'},
    'intention': {'possible', 'set_aside', 'withdrawn'},
}
DEFAULT = dict(autobiography='current', belief='uncertain', interest='current', intention='possible')


def setup(db):
    db.execute("""CREATE TABLE IF NOT EXISTS self_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT, revision INTEGER NOT NULL,
        archived INTEGER NOT NULL, record TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS self_versions (
        id INTEGER NOT NULL, revision INTEGER NOT NULL, record TEXT NOT NULL,
        PRIMARY KEY(id, revision))""")


def get(db, ident, revision=None):
    integer(ident)
    if revision is None:
        row = db.execute('SELECT record FROM self_records WHERE id=?', (ident,)).fetchone()
    else:
        integer(revision)
        row = db.execute('SELECT record FROM self_versions WHERE id=? AND revision=?', (ident,revision)).fetchone()
    if not row:
        raise ValueError('Unknown self record or revision')
    return json.loads(row[0])


def references(db, value):
    if not isinstance(value,list) or len(value)>12:
        raise ValueError('At most 12 links')
    out=[]
    for x in value:
        if not isinstance(x,dict):
            raise ValueError('Expected a memory or self-record reference')
        i=integer(x.get('id'))
        if x.get('kind')=='memory':
            if set(x)!={'kind','id'} or not db.execute('SELECT 1 FROM resident_memory WHERE id=?',(i,)).fetchone():
                raise ValueError('Unknown memory reference')
            ref={'kind':'memory','id':i}
        elif x.get('kind')=='self':
            if set(x)-{'kind','id','revision'}:
                raise ValueError('Invalid self-record reference')
            e=get(db,i,x.get('revision'))
            ref={'kind':'self','id':i,'revision':e['revision']}
        else:
            raise ValueError('Links must reference memory or self records')
        if ref not in out:out.append(ref)
    return out


def keywords(value):
    return set(re.findall(r"[^\W_]+", str(value).casefold())) - {'the','a','an','to','and','of','in','is','it','for','on','i','my'}


def summary(e):
    return {**{k:e[k] for k in ('id','revision','kind','status','title','tags','archived','updated_tick')},
            'excerpt':e['body'][:220], 'source':'resident-authored interpretation / intention, not verified fact'}


def linked(db,e,offset=0):
    """One hop, exact immutable references. No recursive expansion or fabricated link."""
    out=[]
    for r in e['links'][offset:offset+4]:
        if r['kind']=='self':
            out.append({'reference':r,'record':summary(get(db,r['id'],r['revision']))})
        else:
            row=db.execute('SELECT tick,kind,data FROM resident_memory WHERE id=?',(r['id'],)).fetchone()
            if row:
                data=json.loads(row[2])
                out.append({'reference':r,'tick':row[0],'memory_kind':row[1],
                            'source':data.get('source','unspecified'),
                            'excerpt':json.dumps(data,ensure_ascii=False)[:240]})
    return out


def search(db,q):
    term=text(q.get('query',''),300); tokens=keywords(term)
    kind=q.get('kind'); include=q.get('include_archived',False)
    if kind is not None and kind not in KINDS:raise ValueError('Unknown self record kind')
    if type(include)!=bool:raise ValueError('Invalid archive filter')
    limit=integer(q.get('limit',6),1,6); offset=integer(q.get('offset',0),0,10000)
    # Exact lexical associations, not semantic similarity. Prefer tag/title matches.
    def candidates():
        for (raw,) in db.execute('SELECT record FROM self_records WHERE archived=0 OR ?=1',(int(include),)):
            e=json.loads(raw)
            if kind and e['kind']!=kind:continue
            high=keywords(e['title']+' '+' '.join(e['tags']))
            score=3*len(tokens & high)+len(tokens & keywords(e['body']))
            if tokens and not score:continue
            yield score,e
    ranked=heapq.nlargest(offset+limit+1,candidates(),key=lambda x:(x[0],x[1]['updated_tick'],x[1]['id']))
    page=ranked[offset:offset+limit]
    return {'records':[summary(e) for _,e in page],
            'next_offset':offset+limit if len(ranked)>offset+limit else None}


def context(db,a):
    # A few optional associations to the current place/activity, not a queue.
    return {'related':search(db,{'query':a['site']+' '+a['activity'],'limit':4})['records'],
            'recent':search(db,{'limit':3})['records']}


def action(db,s,a,q):
    k=q['action'];tick=s['tick']
    if k=='self_search':return search(db,q)
    if k=='self_open':
        e=get(db,q.get('id'),q.get('record_revision'))
        offset=integer(q.get('link_offset',0),0,len(e['links']))
        return dict(e,associations=linked(db,e,offset),next_link_offset=offset+4 if offset+4<len(e['links']) else None)
    if k=='memory_open':
        ident=integer(q.get('id'))
        row=db.execute('SELECT tick,kind,data FROM resident_memory WHERE id=?',(ident,)).fetchone()
        if not row:raise ValueError('Unknown memory')
        raw=row[2];offset=integer(q.get('offset',0),0,len(raw));end=min(len(raw),offset+3000)
        return {'id':ident,'tick':row[0],'kind':row[1],'source':json.loads(raw).get('source','unspecified'),
                'json_page':raw[offset:end],'offset':offset,'next_offset':end if end<len(raw) else None}

    ident=q.get('id'); old=get(db,ident) if ident is not None else None
    if old and (type(q.get('record_revision'))!=int or q['record_revision']!=old['revision']):
        raise ValueError('Stale self record revision')
    if k=='self_restore':
        if old is None:raise ValueError('Existing record required')
        e=get(db,ident,integer(q.get('restore_revision')))
    elif k=='self_archive':
        if old is None or type(q.get('archived'))!=bool:raise ValueError('Existing record and archive flag required')
        e=dict(old,archived=q['archived'])
    elif k=='self_save':
        kind=q.get('kind',old['kind'] if old else None)
        if kind not in KINDS or old and kind!=old['kind']:
            raise ValueError('Choose a record kind; existing kinds are immutable')
        state=q.get('status',old['status'] if old else DEFAULT[kind])
        if state not in KINDS[kind]:raise ValueError('Invalid status for this kind')
        tags=q.get('tags',old['tags'] if old else [])
        if not isinstance(tags,list) or len(tags)>10:raise ValueError('At most 10 tags')
        e={'kind':kind,'status':state,
           'title':text(q.get('title',old['title'] if old else ''),120),
           'body':text(q.get('body',old['body'] if old else ''),2000,True),
           'tags':list(dict.fromkeys(text(t,40,True) for t in tags)),
           'links':references(db,q.get('links',old['links'] if old else [])),
           'archived':old['archived'] if old else False}
    else:raise ValueError('Unknown continuity action')
    if old is None:
        ident=db.execute("INSERT INTO self_records(revision,archived,record) VALUES(1,0,'{}')").lastrowid
    e.update(id=ident,revision=old['revision']+1 if old else 1,
             created_tick=old['created_tick'] if old else tick,updated_tick=tick,
             visibility='private',source='resident-authored; not verified fact')
    raw=json.dumps(e,ensure_ascii=False)
    db.execute('UPDATE self_records SET revision=?,archived=?,record=? WHERE id=?',(e['revision'],int(e['archived']),raw,ident))
    db.execute('INSERT INTO self_versions VALUES(?,?,?)',(ident,e['revision'],raw))
    return summary(e)
