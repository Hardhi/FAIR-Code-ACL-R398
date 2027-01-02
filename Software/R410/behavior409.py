"""R409 deterministic input features. No targets, example outputs or code execution in selection."""
from common410 import *
import re
import logic408 as old
from collections import Counter

# This extractor describes witnesses, not program correctness. No parsing code as data.
PATTERNS={
    'duplicate':r'\b(?:duplicates?|repeated (?:values?|elements?)|identical elements?)\b',
    'empty':r'\b(?:empty|length (?:0|zero))\b',
    'negative':r'\bnegative\b',
    'zero':r'\b(?:0|zero)\b',
    'singleton':r'\b(?:length (?:1|one)|single[- ]element|singleton)\b',
    'ascending':r'\b(?:ascending|non[- ]?decreasing|sorted)\b',
    'descending':r'\b(?:descending|non[- ]?increasing|reverse[- ]sorted)\b',
    'mixed_case':r'\bmixed[- ]case\b',
    'uniform':r'\b(?:all (?:the )?same|all (?:elements|values) are equal)\b',
    'even':r'\beven\b','odd':r'\bodd\b'}
def requested(q):
    return {tag for tag,rx in PATTERNS.items() if re.search(rx,q,re.I)}

def values(x):
    if isinstance(x,list) and len(x)==2 and isinstance(x[1],str):
        try:
            z=ast.literal_eval(x[1])
            if isinstance(z,list) and pub.simple(z):return z
        except pub.BAD:pass
        return []
    if not isinstance(x,str):return []
    # STDIN features guide exploration only: a header is not proof of a semantic role.
    result=[]
    for line in x.splitlines():
        fields=line.split()
        if 0<len(fields)<=128 and all(re.fullmatch(r'-?[0-9]{1,15}',s) for s in fields):
            result.append(list(map(int,fields)))
        elif len(line)<=512:result.append(line)
    return result

def describe(x):
    features=set()
    for arg in values(x):
        if isinstance(arg,(str,list,tuple)):
            if len(arg)==0:features.add('empty')
            if len(arg)==1:features.add('singleton')
            if len(arg)>1:
                count=len(set(map(repr,arg)))
                if count<len(arg):features.add('duplicate')
                if count==1:features.add('uniform')
                if all(type(i)==int for i in arg):
                    if list(arg)==sorted(arg):features.add('ascending')
                    if list(arg)==sorted(arg,reverse=True):features.add('descending')
            if isinstance(arg,str) and not arg.isupper() and not arg.islower() and arg.lower()!=arg.upper():
                features.add('mixed_case')
        for n in (arg if isinstance(arg,(tuple,list)) else [arg]):
            if type(n)!=int:continue
            if n<0:features.add('negative')
            if n==0:features.add('zero')
            features.add('even' if n%2==0 else 'odd')
    return features

def single_edit(x,y):
    if not (isinstance(x,list) and isinstance(y,list) and x[0]==y[0]):return False
    a,b=values(x),values(y)
    def diff(u,v):
        if type(u)!=type(v):return 2
        if isinstance(u,(list,tuple)):
            if len(u)!=len(v):return 2
            return sum(diff(c,d) for c,d in zip(u,v))
        return int(u!=v)
    return bool(a) and diff(a,b)==1

def offer(q,candidates,history):
    # candidates = inputs only. Case IDs are content hashes, not the original positions.
    want=requested(q)
    tested=[a for a in history if a.get('case') is not None]
    covered=set().union(*(describe(a['input']) for a in tested))
    unbound=[a for a in tested if a['state'] in pipe.F and not a['links']]
    base=(unbound or tested or [None])[-1]
    def profile(x):
        tags=describe(x)
        contrast=bool(base and single_edit(base['input'],x))
        return (len((want-covered)&tags),int(contrast),len(tags-covered))
    rank={n:profile(x) for n,x in candidates.items()}
    if not rank:return [],{}
    best=max(rank.values())
    # No judgement by lexical proximity: let Reviewer choose from the maximal set.
    tied=sorted([n for n,v in rank.items() if v==best],key=lambda n:dig(candidates[n]))
    return tied,dict(wanted=sorted(want),still_unseen=sorted(want-covered),
                     mode='test_unbound_failure' if unbound else 'contrast' if tested else 'initial',
                     rank=list(best))

# Allow only directly refutable outcome claims. Never treat a matching input as proof of a cause.
SUB=r'(?:the|this) (?:code|program|solution|function|implementation|algorithm)'
CORE=r'(?:can '+SUB+r' correctly handle|does '+SUB+r' correctly handle|is '+SUB+r' capable of correctly handling)'
ALL=r'(?:all|every) (?:(?:possible|given|valid|legal) )?(?:inputs?|input cases?|input scenarios?|test cases?|input values?)'
FORBID=r'\b(?:if|assuming|unless|except|excluding|only|under|provided|restricted|without|where|whose|which|within|hypothetically|instead|time|space|memory|efficiently|complexity|syntax|fixed|modified|would|should)\b'
def support(q,x,e):
    if not j.clauses.checked_failure(x,e):return
    t=' '.join(q.casefold().split())
    t=re.sub(r'^\d+[.)]\s+','',t)
    if re.search(FORBID,t) or t.count('?')!=1 or not t.endswith('?'):return
    # A failure falsifies the universal part only. An illustrative example is not a diagnosis.
    if re.fullmatch(CORE+' '+ALL+r'(?:, including (?:edge cases|boundary cases|special cases)(?: and (?:special characters|boundary conditions|exceptional inputs))?)?\?',t):
        return 'universal_output_only'
    if not isinstance(x,list):return
    args=values(x)
    if len(args)!=1 or not isinstance(args[0],(list,tuple,str)):return
    arg=args[0]
    kind='string' if isinstance(arg,str) else 'tuple' if isinstance(arg,tuple) else '(?:list|array)'
    # Exact grammar for independent predicates; no fuzzy matching on root causes.
    noun=r'(?:(?:an?|the) )?'+kind
    patterns={'empty':r'(?:an? )?empty '+kind,
              'singleton':noun+r' (?:of|with) length (?:1|one)',
              'duplicate':noun+r' (?:containing|with) (?:duplicate|repeated) (?:values|elements|characters)',
              'negative':noun+r' (?:containing|with) negative (?:numbers|values|elements)'}
    for tag,rx in patterns.items():
        if tag in describe(x) and re.fullmatch(CORE+r' (?:the case of )?'+rx+r'\?',t):
            return 'output_on_'+tag+'_input_only'

def bind(r,x,e):
    out=j.clauses.bindings(r,'public',x,e)
    for n in r['cv']:
        key=str(n+1)
        if key not in out:
            claim=support(r['checks'][n],x,e)
            if claim:out[key]=[claim,None]
    return out
