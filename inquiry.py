"""Private persistent map, reading and research ledger; no executable host code."""
import json,math,statistics
from exploration import coordinate
from discovery import INSTRUMENTS
from library import read_book

def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS inquiry (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, revision INTEGER NOT NULL, data TEXT NOT NULL)')
def rows(db,kind=None,public=False):
    try:r=db.execute('SELECT id,kind,revision,data FROM inquiry ORDER BY id').fetchall()
    except __import__('sqlite3').OperationalError:return []
    result=[dict(id=i,kind=k,revision=v,**json.loads(d)) for i,k,v,d in r if kind is None or k==kind]
    return [x for x in result if x['kind']=='marker' and x['shared']] if public else result

def clean(v,n=2000):
    if not isinstance(v,str) or len(v)>n:raise ValueError('Invalid text')
    return v.strip()
def action(db,s,a,q):
    k=q['action']; kind={'map_mark':'marker','research_save':'study','book_note':'reading'}.get(k)
    if k=='research_analyze':
        ids=q.get('observation_ids');op=q.get('operation','mean')
        if not isinstance(ids,list) or not 1<=len(ids)<=200 or any(type(i)!=int for i in ids) or len(set(ids))!=len(ids):raise ValueError('Unique observation IDs required')
        values=[];units=set(); instruments=set()
        for i in ids:
            r=db.execute('SELECT record FROM discovery_observations WHERE id=?',(i,)).fetchone()
            if not r:raise ValueError('Unknown observation')
            o=json.loads(r[0]);v=o['reading'].get('value');u=o['reading'].get('unit')
            if type(v) not in (float,int) or not math.isfinite(v):raise ValueError('Numeric measurements required')
            values.append({'id':i,'tick':o['tick'],'site':o['site'],'value':v});units.add(u);instruments.add(o['instrument'])
        if len(units)!=1 or len(instruments)!=1:raise ValueError('Use comparable measurements')
        f={'mean':statistics.mean,'median':statistics.median,'min':min,'max':max,'range':lambda v:max(v)-min(v),'stdev':statistics.stdev}.get(op)
        if f is None or op=='stdev' and len(values)<2:raise ValueError('Unsupported statistic or insufficient measurements')
        return {'operation':op,'value':f([x['value'] for x in values]),'unit':next(iter(units)),'series':sorted(values,key=lambda x:x['tick']),'note':'Descriptive statistic, not a causal inference.'}
    if k=='inquiry_list':return rows(db,q.get('kind'))
    if not kind:raise ValueError('Unknown inquiry action')
    old=None;i=q.get('id');revision=1
    if i is not None:
        if type(i)!=int:raise ValueError('Invalid ID')
        r=db.execute('SELECT revision,data FROM inquiry WHERE id=? AND kind=?',(i,kind)).fetchone()
        if not r or q.get('record_revision',q.get('revision'))!=r[0]:raise ValueError('Stale or unknown revision')
        revision=r[0]+1;old=json.loads(r[1])
        if q.get('delete') is True:db.execute('DELETE FROM inquiry WHERE id=?',(i,));return {'deleted':i}
    data={'title':clean(q.get('title',''),160),'note':clean(q.get('note',''),12000),'tick':s['tick'],'shared':False}
    if not data['title']:raise ValueError('Title required')
    if kind=='marker':
        x,y=q.get('x'),q.get('y');coordinate(x,y);data.update(x=x,y=y,shared=q.get('shared') is True)
        # Shared marker text is explicitly selected by resident, never private records.
    elif kind=='study':
        data['question']=clean(q.get('question',''),2000);data['hypothesis']=clean(q.get('hypothesis',''),2000)
        data['sites']=q.get('sites',[])
        if not isinstance(data['sites'],list) or len(data['sites'])>50:raise ValueError('Invalid sampling sites')
        from geography import GRAPH
        if any(not isinstance(v,str) or v not in GRAPH for v in data['sites']):raise ValueError('Unknown sampling site')
        ids=q.get('observation_ids',[])
        if not isinstance(ids,list) or len(ids)>200 or any(type(j)!=int or not db.execute('SELECT 1 FROM discovery_observations WHERE id=?',(j,)).fetchone() for j in ids):raise ValueError('Unknown observation')
        data['observation_ids']=ids
    else:
        book=q.get('book');b=read_book(book);page=q.get('chapter',0)
        if type(page)!=int or not 0<=page<len(b['chapters']):raise ValueError('Unknown chapter')
        data.update(book=book,chapter=page)
    if i is None:i=db.execute('INSERT INTO inquiry(kind,revision,data) VALUES(?,?,?)',(kind,revision,json.dumps(data))).lastrowid
    else:db.execute('UPDATE inquiry SET revision=?,data=? WHERE id=?',(revision,json.dumps(data),i))
    return dict(id=i,kind=kind,revision=revision,**data)
