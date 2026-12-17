"""Optional one-shot wake conditions, durable and driven by world events.

A fulfilled condition grants a decision opportunity, not a task. No schedule is
created by default. World ticks latch transient weather changes, even offline
from the decision worker. No wall-clock catch-up or forced decisions.
"""
import json
from intellectual import integer

EVENTS={'correspondence','rain_begins','rain_ends','delivery','arrival'}


def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS resident_wake (id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL)')


def load(db):
    row=db.execute('SELECT data FROM resident_wake WHERE id=1').fetchone()
    return json.loads(row[0]) if row else None


def save(db,w):
    if w is None:db.execute('DELETE FROM resident_wake WHERE id=1')
    else:db.execute('INSERT OR REPLACE INTO resident_wake VALUES(1,?)',(json.dumps(w),))


def mail_cursor(db):
    # Incoming only. Existing/replayed envelopes do not wake.
    return [db.execute('SELECT coalesce(max(id),0) FROM agency_inbox').fetchone()[0],
            db.execute("SELECT coalesce(max(rowid),0) FROM peer_letters WHERE direction='incoming'").fetchone()[0]]


def validate(q,action):
    if not isinstance(q,dict) or set(q)-{'after_ticks','events'}:
        raise ValueError('Invalid wake conditions')
    delay=q.get('after_ticks')
    if delay is not None:integer(delay,1,96*120)
    events=q.get('events',[])
    if not isinstance(events,list) or any(not isinstance(e,str) or e not in EVENTS for e in events) or len(events)>len(EVENTS):
        raise ValueError('Unknown wake event')
    if len(set(events))!=len(events):raise ValueError('Duplicate wake event')
    if 'arrival' in events and action not in ('walk','roam','wander'):
        raise ValueError('Arrival wake must accompany a journey')
    if delay is None and not events:raise ValueError('Choose a time or at least one event')
    return delay,events


def arm(db,s,q,action):
    delay,events=validate(q,action)
    w={'armed_tick':s['tick'],'due_tick':s['tick']+delay if delay is not None else None,
       'events':events,'mail':mail_cursor(db),'rain':s['rain_mm']>0,
       'deliveries':s['home']['domestic']['deliveries'],
       'arrival_cursor':db.execute("SELECT coalesce(max(id),0) FROM resident_events WHERE kind='arrival'").fetchone()[0],
       'ready':[]}
    save(db,w)
    return w


def refresh(db,s):
    w=load(db)
    if w is None:return None
    # Latch reasons at the first observation, retain through pauses and failures.
    before=json.dumps(w)
    def fire(reason):
        if not any(r['reason']==reason for r in w['ready']):
            w['ready'].append({'reason':reason,'tick':s['tick']})
    if w['due_tick'] is not None and s['tick']>=w['due_tick']:fire('time')
    events=w['events']
    now=s['rain_mm']>0
    if now!=w['rain']:
        event='rain_begins' if now else 'rain_ends'
        if event in events:fire(event)
        w['rain']=now
    if 'delivery' in events and s['home']['domestic']['deliveries']>w['deliveries']:fire('delivery')
    if 'correspondence' in events and any(n>o for n,o in zip(mail_cursor(db),w['mail'])):fire('correspondence')
    if 'arrival' in events and db.execute("SELECT 1 FROM resident_events WHERE kind='arrival' AND id>? LIMIT 1",(w['arrival_cursor'],)).fetchone():fire('arrival')
    if json.dumps(w)!=before:save(db,w)
    return w


def context(w):
    if w is None:return None
    return {k:w[k] for k in ('armed_tick','due_tick','events','ready')}
