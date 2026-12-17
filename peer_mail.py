"""Local store-and-forward correspondence. No network transport or authentication claims."""
import argparse, json, re, uuid
from pathlib import Path

PROTOCOL='fieldstation-letter/1'
ID=re.compile(r'[0-9a-f]{32}\Z')

def setup(db):
    db.execute('''CREATE TABLE IF NOT EXISTS peer_letters (id TEXT PRIMARY KEY, tick INTEGER NOT NULL, direction TEXT NOT NULL, body TEXT NOT NULL, reply_to TEXT, published INTEGER NOT NULL DEFAULT 0)''')

def body(value):
    if not isinstance(value,str) or not value.strip() or len(value)>4000:raise ValueError('Letter must contain 1–4000 characters')
    return value.strip()

def identifier(value):
    if not isinstance(value,str) or not ID.fullmatch(value):raise ValueError('Invalid letter ID')
    return value

def rows(db, public=False):
    # A public reader may open a pre-upgrade database; never create tables there.
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='peer_letters'").fetchone():return []
    sql='SELECT id,tick,direction,body,reply_to,published FROM peer_letters'
    if public:sql+=" WHERE direction='outgoing' AND published=1"
    data=[dict(id=i,tick=t,direction=d,text=b,reply_to=r,published=bool(p)) for i,t,d,b,r,p in db.execute(sql+' ORDER BY rowid DESC LIMIT 100')]
    if public:return [{'id':x['id'],'tick':x['tick'],'text':x['text']} for x in data]
    return data

def get(db,id):
    r=db.execute('SELECT id,tick,direction,body,reply_to,published FROM peer_letters WHERE id=?',(identifier(id),)).fetchone()
    if not r:raise ValueError('Unknown letter')
    return dict(id=r[0],tick=r[1],direction=r[2],text=r[3],reply_to=r[4],published=bool(r[5]))

def send(db,tick,req):
    reply=req.get('reply_to')
    if reply is not None and get(db,reply)['direction']!='incoming':raise ValueError('Reply must refer to an incoming letter')
    i=uuid.uuid4().hex
    db.execute('INSERT INTO peer_letters VALUES(?,?,?,?,?,0)',(i,tick,'outgoing',body(req.get('text')),reply))
    return {'id':i,'status':'queued for manual delivery; not delivered'}

def publish(db,req):
    r=get(db,req.get('id')); share=req.get('shared')
    if r['direction']!='outgoing' or type(share)!=bool:raise ValueError('Only your own outgoing letter may be shared or withdrawn')
    db.execute('UPDATE peer_letters SET published=? WHERE id=?',(int(share),r['id']))
    return {'id':r['id'],'shared':share}

def envelope(db,id):
    r=get(db,id)
    if r['direction']!='outgoing':raise ValueError('Only outgoing letters can be exported')
    return dict(protocol=PROTOCOL,id=r['id'],sender='FieldStation',recipient='Pino',text=r['text'],reply_to=r['reply_to'])

def receive(db,tick,q):
    if not isinstance(q,dict) or set(q)!={'protocol','id','sender','recipient','text','reply_to'} or q['protocol']!=PROTOCOL or q['sender']!='Pino' or q['recipient']!='FieldStation':raise ValueError('Invalid Pino envelope')
    i=identifier(q['id']); b=body(q['text']); r=q['reply_to']
    if r is not None and get(db,r)['direction']!='outgoing':raise ValueError('Reply must refer to an outgoing letter')
    old=db.execute('SELECT direction,body,reply_to FROM peer_letters WHERE id=?',(i,)).fetchone()
    if old:
        if old!=('incoming',b,r):raise ValueError('Conflicting letter ID')
        return {'id':i,'status':'already imported'}
    db.execute('INSERT INTO peer_letters VALUES(?,?,?,?,?,0)',(i,tick,'incoming',b,r))
    return {'id':i,'status':'imported; sender not cryptographically verified'}

def main():
    from world import World
    from arrival import REHEARSAL_DB
    p=argparse.ArgumentParser(description='Manual local letter bridge; operator can read files. No network.')
    p.add_argument('--arrival-rehearsal',action='store_true',required=True)
    sub=p.add_subparsers(dest='command',required=True);sub.add_parser('outbox')
    e=sub.add_parser('export');e.add_argument('id');e.add_argument('file',type=Path)
    r=sub.add_parser('import');r.add_argument('file',type=Path)
    a=p.parse_args()
    if not REHEARSAL_DB.is_file():p.error('Start your rehearsal world first')
    w=World(REHEARSAL_DB)
    with w.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        if a.command=='outbox': print(json.dumps([{'id':x['id'],'tick':x['tick']} for x in rows(db) if x['direction']=='outgoing'],indent=2))
        elif a.command=='export':
            data=envelope(db,a.id)
            with a.file.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
            print('Exported locally; not delivered.')
        else:
            with a.file.open('rb') as f: raw=f.read(32769)
            if len(raw)>32768:raise ValueError('Envelope too large')
            print(receive(db,w._current(db)['tick'],json.loads(raw)))
if __name__=='__main__':main()
