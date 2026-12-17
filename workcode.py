"""A finite, numeric, resident-authored language. Never executes Python source.
Expressions are interpreted from an allowlisted AST; JSON instructions are bounded.
"""
import ast, math, operator, re
from copy import deepcopy
import creative

BIN={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Mod:operator.mod}
CMP={ast.Lt:operator.lt,ast.LtE:operator.le,ast.Gt:operator.gt,ast.GtE:operator.ge,ast.Eq:operator.eq,ast.NotEq:operator.ne}
FUN={'sin':math.sin,'cos':math.cos,'sqrt':math.sqrt,'abs':abs,'min':min,'max':max,'round':round}
INPUTS=('tick','day','minute','air_c','rain_mm','canopy','temperature_c','light','press','pi')
NAME=re.compile(r'[a-z][a-z0-9_]{0,23}\Z')

def number(x):return creative.num(x,-1e9,1e9)
def expression(value,env):
    if type(value) in (int,float):return number(value)
    if not isinstance(value,str) or len(value)>160:raise ValueError('Invalid numeric expression')
    try:root=ast.parse(value,mode='eval')
    except (SyntaxError,RecursionError):raise ValueError('Invalid expression') from None
    if sum(1 for _ in ast.walk(root))>64:raise ValueError('Expression too complex')
    def ev(n):
        if isinstance(n,ast.Constant):return number(n.value)
        if isinstance(n,ast.Name) and n.id in env:return number(env[n.id])
        if isinstance(n,ast.BinOp) and type(n.op) in BIN:return number(BIN[type(n.op)](ev(n.left),ev(n.right)))
        if isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub):return number(ev(n.operand)*(1 if isinstance(n.op,ast.UAdd) else -1))
        if isinstance(n,ast.Compare) and len(n.ops)==1 and type(n.ops[0]) in CMP:return int(CMP[type(n.ops[0])](ev(n.left),ev(n.comparators[0])))
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in FUN and not n.keywords and 1<=len(n.args)<=4:return number(FUN[n.func.id](*[ev(a) for a in n.args]))
        raise ValueError('Unsupported expression')
    try:return ev(root.body)
    except (ArithmeticError,TypeError,RecursionError):raise ValueError('Invalid arithmetic') from None

def name(x):
    if not isinstance(x,str) or not NAME.fullmatch(x) or x in INPUTS or x in FUN:raise ValueError('Invalid variable name')
    return x

def run(code,inputs=None,variables=None,mode='device'):
    env={'pi':math.pi,**(inputs or {}),**(variables or {})};saved=dict(variables or {});parts=[];out={};tones=[];budget=256
    def block(rows,depth=0):
        nonlocal budget
        if depth>6:raise ValueError('Instructions nested too deeply')
        for q in creative.rows(rows,128):
            budget-=1
            if budget<0:raise ValueError('Instruction budget exceeded')
            op=q.get('op')
            if op=='set':
                k=name(q.get('name'));v=expression(q.get('value'),env);env[k]=v;saved[k]=v
                if len(saved)>24:raise ValueError('Too many variables')
            elif op=='repeat':
                k=name(q.get('var','i'));n=expression(q.get('count'),env)
                if int(n)!=n or not 0<=n<=64:raise ValueError('Repeat count outside 0–64')
                old=env.get(k);had=k in env
                for i in range(int(n)):
                    env[k]=i;block(q.get('body'),depth+1)
                if had:env[k]=old
                else:env.pop(k,None)
            elif op=='if':block(q.get('then',[]) if expression(q.get('test'),env) else q.get('else',[]),depth+1)
            elif op=='part' and mode=='geometry':
                def vec(k):
                    v=q.get(k)
                    if not isinstance(v,list) or len(v)!=3:raise ValueError('Three coordinates required')
                    return [expression(x,env) for x in v]
                parts.append({'at':vec('at'),'size':vec('size'),'color':creative.color(q.get('color','#ae8b61'))})
                if len(parts)>64:raise ValueError('Too many parts')
            elif op=='display' and mode=='device':
                k=creative.string(q.get('label'),48);out[k]=expression(q.get('value'),env)
                if len(out)>12:raise ValueError('Too many display fields')
            elif op=='tone' and mode=='device':
                tones.append({'pitch':creative.num(expression(q.get('pitch'),env),36,96),'seconds':creative.num(expression(q.get('seconds',.2),env),.05,2)})
                if len(tones)>12 or sum(t['seconds'] for t in tones)>6:raise ValueError('Tone budget exceeded')
            else:raise ValueError('Unsupported instruction')
    block(code)
    return {'variables':saved,'parts':parts,'display':out,'tones':tones}

def geometry(code):return run(code,mode='geometry')['parts']
def validate_device(code):
    if not isinstance(code,dict) or set(code)-{'press','tick'} or not code:raise ValueError('Use press and/or tick handlers')
    # Validate structure across both branches, even when not reached by test input.
    def check(rows,depth=0):
        if depth>6:raise ValueError('Instructions nested too deeply')
        for q in creative.rows(rows,128):
            op=q.get('op')
            if op=='if':check(q.get('then',[]),depth+1);check(q.get('else',[]),depth+1)
            elif op=='repeat':name(q.get('var','i'));check(q.get('body'),depth+1)
            elif op=='set':name(q.get('name'))
            elif op=='display':creative.string(q.get('label'),48)
            elif op=='tone':pass
            else:raise ValueError('Unsupported device instruction')
    import json
    if len(json.dumps(code,allow_nan=False))>12000:raise ValueError('Program too large')
    for rows in code.values():check(rows)
    return deepcopy(code)

def execute(device,s,location,event):
    from geography import SITES
    loc=SITES[location];h=s['habitats'][loc['habitat']]
    inputs={k:s[k] for k in ('tick','day','minute','air_c','rain_mm')};inputs.update(canopy=s['environment']['canopy'],temperature_c=h['temperature'],light=h['light'],press=int(event=='press'))
    if location.startswith('home:') and device.get('indoors'):
        indoor=s['home']['indoors'][loc['structure']];inputs.update(temperature_c=indoor['temperature_c'],light=indoor['daylight'])
    result=run(device['code'].get(event,[]),inputs,device.get('variables',{}));device.update(variables=result['variables'],display=result['display'],tones=result['tones'],last_tick=s['tick'],last_event=event,error=None)
    return result

def advance(s):
    # Only installed devices run; at most eight tick programs may be installed.
    for o in s['home']['objects']+s['home'].get('outdoor_objects',[]):
        d=o['state'].get('device')
        if not d or 'tick' not in d['code'] or d.get('paused'):continue
        loc=o.get('site') or 'home:'+o['structure'];d['indoors']=bool(o.get('room'))
        try:execute(d,s,loc,'tick')
        except ValueError as e:d.update(error=str(e),paused=True,tones=[])
    return s
