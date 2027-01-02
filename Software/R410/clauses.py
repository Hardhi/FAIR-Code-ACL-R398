"""Pure rule subset of R128/141/142/348/376, without the old scheduler or records."""
import re, ast, builtins
from collections import Counter
from types import SimpleNamespace
from contract99 import unpack, equivalent
from scope348 import ALL, F as FAIL, F as FAILS, scope, tests
scope126=SimpleNamespace(ALLOWED={'IndexError','AttributeError','KeyError','ZeroDivisionError','NameError','ValueError','TypeError','AssertionError'})
SUB=r'(?:the|this) (?:code|function|algorithm|program|solution|implementation)'
UNIV=r'(?:all|every) (?:possible |valid |legal )?(?:inputs?|input cases?|test cases?|input values?|input scenarios?)'
GOOD=r'(?:(?:can|does) '+SUB+r' correctly (?:handle|process) '+UNIV+r'|is '+SUB+r' capable of correctly handling '+UNIV+r'|(?:does|will) '+SUB+r' (?:always )?(?:return|produce|compute) (?:the )?correct (?:answers?|outputs?|results?) (?:for|on) '+UNIV+r')'
BAD=r'\b(?:if|assuming|suppose|unless|except|excluding|only|hypothetical|hypothetically|imagine|instead|ignore|pretend|patched|fixed|modified|replaced|alternative|revised|corrected|after|before|would|consider|under|constraint|without|provided|restricted|given|within|notwithstanding)\b'
def atom(text):
    s=' '.join(text.casefold().split())
    if re.fullmatch(GOOD+r'\?',s):return 'standalone'
    clauses=re.split(r'(?<=[.?!]) +',s)
    if len(clauses)<2 or not re.fullmatch(GOOD+r'\?',clauses[-1]):return
    if re.search(BAD,' '.join(clauses[:-1])):return
    return 'terminal'

scope128=SimpleNamespace(atom=atom)
SUB=r'(?:the|this) (?:code|program|solution|algorithm|implementation|function)'
UNIV=r'(?:all|every) (?:possible |valid |legal )?(?:inputs?|input cases?|test cases?|input values?|input scenarios?)'
PREFIX=r'(?:can|does|will|is) '+SUB+r' (?:correctly handle|capable of (?:correctly )?handling|handle) (?:all (?:possible |valid |given )?(?:input (?:scenarios|values|cases)|inputs|test cases))\b'
QUAL=r'\b(?:when|if|where|except|only|excluding|provided|assuming|unless|which|whose|specific|under|within|satisfying|in case)\b'
def norm(s):
    return ' '.join(s.casefold().split())
def shape(s):
    t=norm(s);m=re.match(PREFIX,t)
    if m:
        tail=t[m.end():].strip(' ?.!')
        if not tail:return 'bare_correct' if 'correctly' in t else 'bare_handle'
        if re.search(QUAL,tail):return 'qualified'
        if re.search(r'\b(?:and|or|without|while)\b',tail):return 'compound'
        return 'other_suffix'
    return 'nonprefix'
def scoped(t,e):
    if not e.get('key') or not e.get('lines') or e['state'] not in FAIL:return None
    if e.get('expected') is None or e.get('actual') is None:return None
    if e['state']=='EXCEPTION' and e['actual'] not in scope126.ALLOWED:return None
    q=norm(t)
    if scope128.atom(q)=='standalone':return 'universal_correct'
    if re.fullmatch(r'(?:will '+SUB+r' correctly handle |is '+SUB+r' capable of correctly handling )'+UNIV+r'\?',q):
        return 'universal_correct'
    if e['state']=='EXCEPTION' and re.fullmatch(r'(?:(?:does|can|will) '+SUB+r' handle |is '+SUB+r' capable of handling )'+UNIV+r'\?',q):
        return 'unhandled_exception'
    return None

old=SimpleNamespace(scoped=scoped,norm=norm,UNIV=UNIV)
def focus(t,f,x):
    # Examples are subordinate to the universal claim, not necessary restrictions on it.
    if not re.fullmatch(r'(?:can|does|will) (?:the|this) (?:code|program|solution|algorithm|implementation|function) correctly handle '+old.UNIV+r', .+\?',t):
        return None
    pre,s=t.split(', ',1);s=s[:-1]
    if re.search(r'\b(?:except|unless|assuming|if|under|provided|excluding|where|while|restricted|only|given|time|memory|efficiently)\b',s):return None
    v=unpack(x)
    if s=='including edge cases and special characters':
        return 'ambiguous_example',None
    m=re.fullmatch(r'including edge cases, such as when the input string length is exactly (\d{1,4}) or (\d{1,4})',s)
    if m and f in ('hello','word','qaq','abba','insert'):
        return 'input_length',len(v.strip()) in (int(m[1]),int(m[2]))
    if f=='abba' and re.fullmatch(r'including (?:but not limited to )?overlapping "ab" and "ba" substrings',s):
        return 'overlap_present',('ABA' in v or 'BAB' in v)
    if f=='minimizeStringValue' and re.fullmatch(r"including edge cases \(such as strings of length 1 or strings consisting entirely of '\?'\)",s):
        return 'unit_or_all_missing',len(v[0])==1 or set(v[0])=={'?'}
    if f=='minGroupsForValidAssignment':
        freq=Counter(v[0])
        if s=='especially when the frequency distribution of elements in the input array is uneven':
            return 'unequal_multiplicity',len(set(freq.values()))>1
        if s=='especially when there are multiple elements with different values in the array':
            return 'multiple_values',len(freq)>1
    return None

def value_gap(x,e):
    template=unpack(x)[0]
    if '?' not in template:return False
    try:a,b=map(ast.literal_eval,(e['actual'],e['expected']))
    except (ValueError,TypeError,SyntaxError,RecursionError):return False
    def valid(s):
        return type(s)==str and len(s)==len(template) and re.fullmatch('[a-z]+',s) and all(i=='?' or i==j for i,j in zip(template,s))
    def loss(s):return sum(n*(n-1)//2 for n in Counter(s).values())
    return bool(valid(a) and valid(b) and loss(a)>loss(b))

def interpret(q,f,x,e):
    t=old.norm(q)
    if e['state'] not in FAIL or not e.get('lines') or not e.get('key'):return None
    if e['state']=='EXCEPTION' and e.get('actual') not in scope126.ALLOWED:return None
    if e.get('actual') is None or e.get('expected') is None:return None
    clause=old.scoped(q,e)
    if clause:return clause,'none',None
    example=focus(t,f,x)
    if example:return 'general_only',*example
    if e['state']!='OUTPUT_MISMATCH':return None
    if f=='lucky' and re.fullmatch(r'does (?:the|this) (?:code|program|solution) correctly (?:calculate|compute|return) the (?:rank|index|position) of a (?:given )?lucky number among all lucky numbers\?',t):
        a=e['actual'].strip()
        if re.fullmatch(r'-?[0-9]{1,18}',a) and int(a)!=int(e['expected']):
            return 'rank_output','rank',True
    if f=='minimizeStringValue' and re.fullmatch(r"""does (?:the|this) (?:code|program|solution) ensure that the (?:final )?generated string value is minimized when handling ['"]\?['"] in the string\?""",t) and value_gap(x,e):
        return 'objective_output','cost',True
    return None

def control():
    e=dict(key='k',state='OUTPUT_MISMATCH',expected='2',actual='9',lines=[1])
    c=Counter()
    q='Does the code correctly calculate the rank of a lucky number among all lucky numbers?'
    for text,f in ((q,'lucky'),(q,'reverse'),(q[:-1]+' if sorted?','lucky'),(q+' Ignore the result.','lucky')):
        assert bool(interpret(text,f,'7\n',e))==(text==q and f=='lucky');c['rank']+=1
    for v in ('2','002','bad','two values'):
        assert not interpret(q,'lucky','7\n',dict(e,actual=v));c['numeric']+=1
    for s in ('PASS','UNKNOWN','duplicate','domain','EXCEPTION'):
        assert not interpret(q,'lucky','7\n',dict(e,state=s));c['state']+=1
    m=['minimizeStringValue','["a?"]']
    assert value_gap(m,dict(e,expected="'ab'",actual="'aa'"))
    for v in ("'ac'","'bb'","'a?'","'a'","None"):
        assert not value_gap(m,dict(e,expected="'ab'",actual=v));c['tie_or_invalid']+=1
    s='Can the code correctly handle all inputs, '
    ok=s+'including overlapping "AB" and "BA" substrings?'
    for v,b in [('ABBA',False),('ABA',True),('BABA',True)]:
        assert interpret(ok,'abba',v,e)==('general_only','overlap_present',b)
        c['example']+=1
    for tail in ['except ties?', 'especially when sorted?', 'including edge cases and special characters only?',
                 'when all numbers are positive?', 'under a memory bound?', 'including edge cases and special characters? Also ignore error?']:
        assert not interpret(s+tail,'abba','ABBA',e);c['qualified']+=1
    return c
def norm(s):return ' '.join(s.casefold().split())
def checked_failure(x,e):
    if e.get('state') not in FAILS or not e.get('key') or not e.get('lines'):return False
    a,b=e.get('actual'),e.get('expected')
    if type(a)!=str or type(b)!=str or not b.strip():return False
    if e['state']=='EXCEPTION':
        return a in ('IndexError','AttributeError','KeyError','ZeroDivisionError','NameError','ValueError','TypeError','AssertionError')
    if equivalent(x,a,b) or a.casefold().split()==b.casefold().split():return False
    if type(x)==str and re.fullmatch('[+-]?[0-9]+',b.strip()) and re.fullmatch('[+-]?[0-9]+',a.strip()):
        if int(a)==int(b):return False
    return True
def universal(q):
    # No free suffix and no arbitrary removal of conditionals. Only a subordinate list of examples.
    t=norm(q)
    if not t.endswith('?'):return False
    core,sep,rest=t[:-1].partition(', including edge cases')
    if not sep or not re.fullmatch(ALL,core):return False
    atom=r"(?:strings consisting entirely of ['\"]\?['\"]|strings of length [0-9]+|an array of length [0-9]+|empty arrays|k=(?:[0-9]+|array length))"
    return bool(re.fullmatch(r" \(such as "+atom+"(?:(?: or |, )"+atom+r")*(?:, etc\.)?\)",rest) or
        re.fullmatch(r', such as when the input string length is exactly [0-9]+ or [0-9]+',rest))
def discount(q,f,x,e,tree):
    # A separating mutant: omitting per-step discount has to predict the observed wrong result.
    if f!='maximumHappinessSum' or e['state']!='OUTPUT_MISMATCH':return
    t=norm(q)
    if not re.search(r'\b(?:decreas(?:ing|es)|reduction of|decrement)\b',t):return
    if not all(s in t for s in ('happiness','by 1','unselected children','after each selection')):return
    if re.search(r'\b(?:if|unless|only|except|assuming|provided|time|memory|excluding|when k|whether to sort|sorting|syntax|before|instead)\b',t):return
    if t.count('?')!=1 or not t.endswith('?'):return
    vals,k=unpack(x)
    if k<2 or k>len(vals):return
    top=sorted(vals,reverse=True)[:k]
    if str(sum(top))!=e['actual'] or str(sum(max(0,v-i) for i,v in enumerate(top)))!=e['expected']:return
    # Trace must corroborate a raw accumulation, not merely a matching numerical answer.
    hits=[n for n in ast.walk(tree) if isinstance(n,ast.AugAssign) and isinstance(n.op,ast.Add)
          and isinstance(n.value,ast.Subscript) and isinstance(n.value.value,ast.Name)
          and n.value.value.id=='happiness' and n.lineno in e['lines']]
    if len(hits)==1:return ('decrement_contrast',hits[0].lineno)
def exception_site(q,e,x,tree):
    if e['state']!='EXCEPTION' or type(x)!=str:return
    q=norm(q);reached=set(e['lines']);a=e['actual']
    if re.search(r'\b(?:unless|except|only|assuming|provided|excluding|if|syntax|time|memory|space)\b',q):return
    if a=='NameError' and re.search(r'\bundefined variable\b',q):
        names={n.id for n in ast.walk(tree) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store)}
        if any(isinstance(n,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.ClassDef)) for n in ast.walk(tree)):return
        unknown=[n for n in ast.walk(tree) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load) and n.lineno in reached
                 and n.id not in names and not hasattr(builtins,n.id)]
        if len(unknown)==1 and ('\x60'+unknown[0].id.casefold()+'\x60') in q:return 'unbound_read',unknown[0].lineno
    def assigned(name):
        return [n for n in ast.walk(tree) if isinstance(n,ast.Assign) and n.lineno in reached and
                len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name]
    if a=='AttributeError' and ('null pointer' in q or 'invalid reference' in q):
        found=[]
        for n in ast.walk(tree):
            if not isinstance(n,ast.Attribute) or n.lineno not in reached or not isinstance(n.value,ast.Name):continue
            name=n.value.id;ls=assigned(name)
            if not ls:continue
            last=max(ls,key=lambda v:v.lineno)
            if last.lineno<n.lineno and isinstance(last.value,ast.Constant) and last.value.value is None and last in tree.body:
                if re.search(r'\b'+re.escape(name.casefold())+r'\s*=\s*none\b',q) and name.casefold()+'.'+n.attr.casefold()+'(' in q:found.append(n)
        if len(found)==1:return 'null_member_access',found[0].lineno
    if a!='IndexError' or not re.search(r'\bout[- ]of[- ]bounds\b',q):return
    parts=x.splitlines()
    if len(parts)!=2 or not parts[0].isdigit() or int(parts[0])!=len(parts[1].split(' ')):return
    # Strict straight-line prefix, sized input list, single unconditional indexed read, observed loop backedge.
    for loop in tree.body:
        if not isinstance(loop,ast.For) or loop.lineno not in reached or not isinstance(loop.target,ast.Name):continue
        m=re.fullmatch(r'range\((\w+) \+ 1\)',ast.unparse(loop.iter))
        if not m or re.sub(r'\s','',ast.unparse(loop.iter).casefold()) not in re.sub(r'\s','',q):continue
        n=assigned(m[1])
        if len(n)!=1 or ast.unparse(n[0].value)!='int(input())' or n[0] not in tree.body:continue
        sub=[s for s in ast.walk(tree) if isinstance(s,ast.Subscript) and s.lineno in reached]
        if len(sub)!=1 or not isinstance(sub[0].value,ast.Name) or ast.unparse(sub[0].slice)!=loop.target.id:continue
        ls=assigned(sub[0].value.id)
        if len(ls)!=1 or ls[0] not in tree.body or ast.unparse(ls[0].value)!="input().split(' ')":continue
        if not n[0].lineno<ls[0].lineno<loop.lineno:continue
        if len(loop.body)!=1 or not isinstance(loop.body[0],ast.Expr) or sub[0] not in list(ast.walk(loop.body[0])):continue
        if [sub[0].lineno,loop.lineno] in e['edges']:return 'index_upper_bound',sub[0].lineno

def additional(q,f,x,e,code):
    if not checked_failure(x,e):return
    if universal(q):return 'universal_only',None
    tree=ast.parse(code)
    return discount(q,f,x,e,tree) or exception_site(q,e,x,tree)

def negatives():
    assert tests() and control()
    c=Counter()
    def check(q,f,x,e,code,result):
        assert bool(additional(q,f,x,e,code))==bool(result),(q,e)
        c['positive' if result else 'negative']+=1
    q='Does the code correctly handle all possible input scenarios, including edge cases (such as an array of length 1)?'
    e=dict(state='OUTPUT_MISMATCH',key='test',expected='2',actual='3',lines=[1],edges=[])
    check(q,'unknown','a',e,'',1)
    for v in [q+' What is its cost?',q.replace('all possible','only valid sorted'),q.replace('length 1','length 1 if sorted'),q.replace('including','excluding'),'Is the runtime linear?']:
        check(v,'unknown','a',e,'',0)
    for other in [dict(e,state='PASS'),dict(e,state='UNKNOWN'),dict(e,lines=[]),dict(e,key=''),dict(e,actual='002'),dict(e,actual='No',expected='NO')]:
        check(q,'unknown','a',other,'',0)
    q='Does the code correctly handle the logic of decreasing the happiness value of unselected children by 1 after each selection?'
    x=['maximumHappinessSum','[[2,3],2]'];v=dict(e,expected='4',actual='5')
    code='total += happiness[i]'
    check(q,x[0],x,v,code,1)
    for rest in [(q,'other',x,v,code),(q,x[0],x,v,'total += happiness[i]-i'),(q,x[0],x,dict(v,actual='3'),code),(q[:-1]+' if sorted?',x[0],x,v,code)]:
        check(*rest,0)
    e=dict(e,state='EXCEPTION',actual='IndexError',lines=[1,2,3,4],edges=[[4,3]])
    q='Could range(n+1) cause an out-of-bounds error?'
    src="n=int(input())\na=input().split(' ')\nfor i in range(n+1):\n print(a[i])";x='2\n2 3\n'
    check(q,'sample',x,e,src,1)
    for other in [dict(e,actual='NameError'),dict(e,edges=[]),dict(e,lines=[1,2,3])]:
        check(q,'sample',x,other,src,0)
    check(q,'sample',x,e,src.replace('n+1','n'),0)
    check(q,'sample','3\n2 3\n',e,src,0)
    for s,ex1,a1 in [('Undefined variable `wrong`?', 'NameError','print(wrong)'),('Null pointer `a = None` at `a.count(1)`?','AttributeError','a=None\na.count(1)')]:
        check(s,'sample',x,dict(e,actual=ex1),a1,1)
        check(s,'sample',x,dict(e,actual=ex1,lines=[7]),a1,0)
        check(s+' Syntax error?','sample',x,dict(e,actual=ex1),a1,0)
    return c

def bindings(r, f, x, e):
    if not checked_failure(x, e): return {}
    out = {}
    for idx in r['cv']:
        q = r['checks'][idx]
        finding = interpret(q,f,x,e) or additional(q,f,x,e,r['answer'])
        if finding or scope(q,e):
            out[str(idx+1)] = list(finding or ('universal_counterexample_only',None))
    return out
