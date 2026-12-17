"""Pre-arrival trial controls. A local application budget, not a provider guarantee."""
from decimal import Decimal, InvalidOperation
import time, json
from pathlib import Path
TRIAL_DB=Path(__file__).parent/'local'/'arrival-trial.sqlite3'
REHEARSAL_DB=TRIAL_DB.with_name('arrival-rehearsal.sqlite3')
MODEL='gpt-5.4-mini-2026-03-17'
# Standard text rates, USD per million tokens. In microdollars per token: .75, 4.50.
# Round up to $1/$5 per million for a conservative estimate. Reserve full context.
INPUT_MAX=400000
OUTPUT_MAX=1200
RESERVE=INPUT_MAX+5*OUTPUT_MAX

def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS trial_settings(id INTEGER PRIMARY KEY CHECK(id=1), budget INTEGER NOT NULL DEFAULT 0, next_wall REAL NOT NULL DEFAULT 0, min_seconds INTEGER NOT NULL DEFAULT 120, fault TEXT)')
    db.execute('INSERT OR IGNORE INTO trial_settings(id) VALUES(1)')
    db.execute('CREATE TABLE IF NOT EXISTS trial_cost(call_id INTEGER PRIMARY KEY, reserved INTEGER NOT NULL, charged INTEGER NOT NULL, input_tokens INTEGER, output_tokens INTEGER)')

def budget_value(s):
    try:
        v=Decimal(s)
        if not v.is_finite() or not Decimal('0')<=v<=Decimal('100'):raise ValueError()
        if v*1000000 != (v*1000000).to_integral_value():raise ValueError()
        return int(v*1000000)
    except (InvalidOperation,ValueError,TypeError):raise ValueError('Budget must be USD 0–100, at most six decimal places')

def spent(db):return db.execute('SELECT COALESCE(SUM(charged),0) FROM trial_cost').fetchone()[0]

def settings(db):
    setup(db)
    budget,wall,pace,fault=db.execute('SELECT budget,next_wall,min_seconds,fault FROM trial_settings WHERE id=1').fetchone()
    return {'budget_micro_usd':budget,'charged_or_reserved_micro_usd':spent(db),'minimum_real_seconds':pace,'next_wall_unix':wall,'fault':fault,'max_reservation_micro_usd':RESERVE,'model':MODEL}

def configure(db,budget=None,pace=None):
    setup(db)
    if budget is not None:
        v=budget_value(budget)
        if v<spent(db):raise ValueError('Cannot lower budget below charged or reserved total')
        db.execute('UPDATE trial_settings SET budget=? WHERE id=1',(v,))
    if pace is not None:
        if type(pace)!=int or not 5<=pace<=86400:raise ValueError('Pace must be 5–86400 seconds')
        db.execute('UPDATE trial_settings SET min_seconds=? WHERE id=1',(pace,))

def ready(db,paid):
    s=settings(db)
    if s['fault']:return 'trial fault; operator review required'
    if time.time()<s['next_wall_unix']:return 'real-time decision cooldown'
    if paid and s['charged_or_reserved_micro_usd']+RESERVE>s['budget_micro_usd']:return 'trial budget limit reached'
    return None

def reserve(db,call,paid):
    if paid:db.execute('INSERT INTO trial_cost VALUES(?,?,?,NULL,NULL)',(call,RESERVE,RESERVE))
    db.execute('UPDATE trial_settings SET next_wall=?+min_seconds WHERE id=1',(time.time(),))

def settle(db,call,usage):
    # Retain full reservation for missing, failed or ambiguous usage. No automatic refunds.
    if usage is None:return
    i,o=usage
    if type(i)!=int or type(o)!=int or not 0<=i<=INPUT_MAX or not 0<=o<=OUTPUT_MAX:
        db.execute("UPDATE trial_settings SET fault='Unexpected provider usage; stop and review' WHERE id=1")
        return
    db.execute('UPDATE trial_cost SET charged=?,input_tokens=?,output_tokens=? WHERE call_id=?',(i+5*o,i,o,call))
