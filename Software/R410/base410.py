"""Input and oracle gate used in R410; no machine-specific scheduler."""
from common410 import *
import logic409 as prior

def gate(r,v):
    """Return None on admission. No prediction, label, score or reference used for scheduling."""
    origin=v['origin'];x=v['x']
    if v not in r['probes'] or obs.ORIGINS.get(origin)!=v['mode']:return 'unregistered_probe'
    if {'declared_io':'debug','question_io':'codeforce','declared_assert':'mbpp',
        'question_args':'live-code-bench'}.get(origin)!=r['source']:return 'source_mismatch'
    # Metadata-only stdin is not self-authenticating. Require the same input in an
    # independent, labelled sample block or the fixed domain parser before execution.
    if origin=='declared_io':
        f=contract99.cx.STD_MAPPING.get(contract99.digest(r['problem'])[:12])
        if f and contract99.expected(f,x) is not None:return None
        if not any(s==lineblock(x) for s,_ in samples(r['problem'])):
            return 'unconfirmed_stdin_ownership'
    # Signature checking and question re-extraction are already pinned in data409.load_rows.
    if origin in ('declared_assert','question_args'):
        try:
            fn,args=pub.header(r['answer'],x[0],origin=='question_args')
            vals=ast.literal_eval(x[1])
            if fn!=x[0] or type(vals)!=list or len(args)!=len(vals) or not pub.simple(vals):
                return 'signature_mismatch'
        except pub.BAD:return 'signature_mismatch'
    return None

def lineblock(x):
    return '\n'.join(line.strip() for line in x.strip().splitlines())

def samples(problem):
    # Retain line boundaries. No substring matches; a heading resets an unfinished block.
    blocks=[]
    mode=None
    for line in problem.splitlines()+['']:
        raw=line.strip()
        m=re.fullmatch(r'(?:sample |example )?(input|output)(?:\s*#?(\d+))?:?',raw.strip('*# -'),re.I)
        if m:
            if m[1].lower()=='input':
                inp=[];num=m[2];mode='input'
            elif mode=='input' and num==m[2] and inp:
                mode='output';out=[]
            else:mode=None
        elif not raw or raw.startswith(chr(96)*3):
            if mode=='output' and out:
                blocks.append(('\n'.join(inp),'\n'.join(out)));mode=None
        elif mode=='input':inp.append(raw)
        elif mode=='output':out.append(raw)
    return blocks

def assess(r,v,pair):
    why=gate(r,v)
    if why:return 'UNKNOWN',why
    q=' '.join(r['problem'].split())
    if obs.AMB.search(q):return 'UNKNOWN','ambiguous_output'
    if v['origin']=='declared_io':
        f=contract99.cx.STD_MAPPING.get(contract99.digest(r['problem'])[:12])
        oracle=contract99.expected(f,v['x']) if f else None
        matches={out for inp,out in samples(r['problem']) if inp==lineblock(v['x'])}
        if oracle is not None and oracle.split()!=v['y'].split():return 'UNKNOWN','conflicting_oracle'
        if (not oracle and not matches) or (matches and matches!={lineblock(v['y'])}):return 'UNKNOWN','unconfirmed_oracle'
        if not obs.SINGLE.search(q) or not obs.scalar('stdin',v['y']):return 'UNKNOWN','unspecified_output'
    if v['origin'].startswith('question_') and not obs.domain(q,v,True).startswith('single_'):
        return 'UNKNOWN','example_not_decisive'
    if v['origin']=='declared_assert' and pair[0].get('status')=='EXCEPTION':
        try:
            if not pub.simple(ast.literal_eval(v['y'])):return 'UNKNOWN','unsupported_assert_value'
        except pub.BAD:return 'UNKNOWN','nonliteral'
    return prior.old.assess(r,v,pair)

def eligible_cases(r):
    allowed=set();rejected=Counter()
    for n,v in enumerate(r['probes'],1):
        reason=gate(r,v)
        if reason:rejected[reason]+=1
        else:allowed.add(n)
    return allowed,dict(rejected)
