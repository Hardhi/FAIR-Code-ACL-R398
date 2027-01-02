"""Pure predicates over validated, replicated observations; no grade or guessed repair."""
from base410 import *

GUARD=re.compile(r'\b(?:if|unless|except|excluding|only|where|under|assuming|without|provided|restricted|after|before|hypothetical|patched|would|instead|not always|time|memory|space|complexity|efficiently|ignore|syntax|line|operator|sorting)\b')
TAIL=r'(?:edge|corner|boundary|extreme|special|exceptional) (?:cases?|conditions?|values?|inputs?)'
TYPE=r'(?P<kind>list|array|tuple|string)'
FEATURES={
    'empty':r'(?:an? )?empty '+TYPE,
    'singleton':r'(?:an? )?'+TYPE+r' (?:of|with) length (?:one|1)',
    'negative':r'(?:an? )?'+TYPE+r' (?:with|containing) negative (?:values|numbers|elements)',
    'duplicate':r'(?:an? )?'+TYPE+r' (?:with|containing) (?:repeated|duplicate) (?:values|elements|characters)',
    'zero':r'(?:an? )?'+TYPE+r' (?:with|containing) (?:a )?(?:zero|0)',
}
def claim(q,problem):
    t=re.sub(r'^\d+[.)]\s+','',' '.join(q.casefold().split()))
    if GUARD.search(t):return ('unresolved',)
    simple=t.endswith('?') and t.count('?')==1
    if simple:
        stem=re.sub(r', (?:including|especially) '+TAIL+r'(?:,? (?:and|or) '+TAIL+r')?\?$','?',t)
        if re.fullmatch(j.clauses.GOOD+r'\?',stem) or re.fullmatch(prior.CORE+' '+prior.ALL+r'\?',stem):
            return ('all',)
        for tag,expr in FEATURES.items():
            m=re.fullmatch(prior.CORE+r' (?:the case of )?'+expr+r'\?',t)
            if m:return ('condition',tag,m['kind'])
    # A question may mention an observed output pattern as well as asking why.
    # Only the observed pattern is eligible; require two distinct independent witnesses.
    if re.search(r'\b(?:bug|cause|reason|fix|change|replace|avoid|prevent|should|could|might|may|never|not|negated)\b',t):
        return ('unresolved',)
    if re.search(r'\b(?:return|returns|returning|produce|produces) (?:the )?(?:opposite|inverted|reversed) (?:result|output|boolean|answer)s?\b',t):
        if re.search(r'\b(?:check whether|check if|determine whether|determine if|return true|return false|yes or no)\b',problem,re.I):
            return ('inversion',)
    if not re.search(r'\b(?:why is|why are|is|are)\s+(?:each|every|all) (?:element|value)s? (?:incremented|decremented) by [1-9]\d{0,4}\b',t):
        return ('unresolved',)
    m=re.search(r'\b(incremented|decremented) by ([1-9]\d{0,4})\b',t)
    return ('offset',int(m[2])*(1 if m[1]=='incremented' else -1))

def applies(spec,x):
    if spec[0]=='all':return True
    if spec[0]!='condition' or not isinstance(x,list):return False
    args=prior.values(x)
    if len(args)!=1:return False
    v=args[0];tag,kind=spec[1:]
    if type(v) is not {'array':list,'list':list,'string':str,'tuple':tuple}[kind]:return False
    if tag=='empty':return len(v)==0
    if tag=='singleton':return len(v)==1
    if tag=='duplicate':return len({repr(i) for i in v})<len(v)
    if not isinstance(v,str) and all(type(i)==int for i in v):
        return any(i<0 for i in v) if tag=='negative' else 0 in v
    return False

def confirmed(a):
    e=a.get('event',{})
    if a['state'] not in pipe.F or e.get('state')!=a['state'] or not e.get('key') or not e.get('lines'):return False
    if a.get('origin')=='declared_assert' and a['state']=='OUTPUT_MISMATCH':
        # Literal equality is case-sensitive, unlike some stdin tasks.
        try:
            y,z=map(ast.literal_eval,(e['expected'],e['actual']))
            return pub.simple(y) and pub.simple(z) and y!=z
        except pub.BAD:return False
    return j.clauses.checked_failure(a['input'],e)

def observation(a):
    if a['state']!='OUTPUT_MISMATCH' or not isinstance(a['input'],list):return
    try:
        y,z=map(ast.literal_eval,(a['event']['expected'],a['event']['actual']))
        if pub.simple(y) and pub.simple(z):return y,z
    except pub.BAD:pass

def polarity(a):
    vals=observation(a)
    if not vals:return
    y,z=vals
    if type(y)==type(z)==bool and y!=z:return ('bool',y)
    if type(y)==type(z)==str:
        for pos,neg in [('yes','no'),('true','false')]:
            if {y.casefold(),z.casefold()}=={pos,neg}:return (pos,y.casefold()==pos)

def offset(a,delta):
    def check(u,v):
        if type(u)!=type(v):return False
        if type(u)==int:return v-u==delta
        return type(u) in (tuple,list) and bool(u) and len(u)==len(v) and all(check(i,j) for i,j in zip(u,v))
    vals=observation(a)
    return bool(vals and type(vals[0]) in (tuple,list) and check(*vals))

def partner(spec,a,events):
    for b in events:
        if b['item']!=a['item'] or b['input']==a['input'] or not confirmed(b):continue
        if b.get('origin')!=a.get('origin') or not isinstance(a['input'],list) or not isinstance(b['input'],list):continue
        if a['input'][0]!=b['input'][0]:continue
        if spec[0]=='inversion':
            x,y=polarity(a),polarity(b)
            if x and y and x[0]==y[0] and x[1]!=y[1]:return b
        if spec[0]=='offset' and offset(a,spec[1]) and offset(b,spec[1]):return b

def relate(r,h):
    """Recompute links from scratch, never use a previous link to prove a new one."""
    spec={str(n+1):claim(r['checks'][n],r['problem']) for n in r['cv']}
    f=contract99.eligible(r) if r['arm']=='typed' else 'public'
    for a in h:
        a['links']={}
        a.pop('corroborates',None)
        if not confirmed(a):continue
        x,e=a['input'],a['event']
        a['links']=j.clauses.bindings(r,f,x,e)
        for it,c in spec.items():
            if it in a['links']:continue
            if applies(c,x):
                a['links'][it]=['universal_output_only' if c[0]=='all' else 'output_on_'+c[1]+'_input_only',None]
            elif str(a['item'])==it and c[0] in ('inversion','offset'):
                b=partner(c,a,h)
                if b:
                    a['corroborates']=b['event']['key']
                    a['links'][it]=['observed_'+c[0]+'_on_two_inputs_only_not_cause',None]
    return evidence(h)

def evidence(h):
    proof=pipe.evidence(h)
    bykey={a['event']['key']:a for a in pipe.proved(h)}
    for it,records in proof.items():
        for rec in records:
            a=bykey[rec['key']]
            if str(a['item'])==it and a.get('corroborates'):
                b=bykey[a['corroborates']]
                assert it in b['links'] and b['state']=='OUTPUT_MISMATCH' and b['item']==a['item']
                rec['card']['second_observation']=dict(input=b['input'],expected=b['event']['expected'],observed=b['event']['actual'])
    return proof
