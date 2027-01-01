"""Re-execute the controlled study's decision logic on logged answers, not a new model run."""
import json
from pathlib import Path
import behavior
from criteria import questions

def lines(path):
    with path.open(encoding='utf-8') as f:
        yield from map(json.loads,f)

def index(path):
    rows=list(lines(path))
    table={r['pid']:r for r in rows}
    assert len(table)==len(rows)
    return table

def read(d):
    p=Path(d)/'controlled'
    return (p,list(lines(p/'pairs.jsonl')),index(p/'programs.jsonl'),
            json.loads((p/'executions.json').read_bytes()),index(p/'blind.jsonl'),index(p/'oracle.jsonl'))

def replay(d):
    p,pairs,programs,events,blind,oracle=read(d)
    assert len(programs)==len(blind)==len(events)==1296 and len(pairs)==len(oracle)==432
    assert set(programs)==set(blind)==set(events)=={x[t] for x in pairs for t in ('bug','clean','rename')}
    assert set(oracle)=={x['bug'] for x in pairs}
    for stage in ['blind','oracle']:
        records=iter(lines(p/(stage+'_calls.jsonl')))
        cache={}
        count=0
        selected=[pid for pid in programs if stage=='blind' or pid in oracle]
        # Cache equality is reconstructed from the redacted prompts. Original token hashes
        # are provenance, not hashes of these substituted strings.
        def ask(role,prompt,n):
            nonlocal count
            key=(prompt,n)
            if key not in cache:
                a=next(records)
                assert (count,i,role,n)==(a['ordinal'],a['index'],a['role'],a['choices']), (stage,i,count,role,n)
                y=a['output']
                if n:
                    assert len(y)==n
                    cache[key]=sorted(range(n),key=lambda j:-y[j])
                else:
                    assert role=='lead' and 1<=len(y)<=80
                    cache[key]=blind[pid]['lead']
                count+=1
            return cache[key]
        if stage=='oracle':
            # Generate the evaluation key only after the entire blind phase.
            gold={}
            for x in pairs:
                r=programs[x['bug']]
                text,bits=questions(dict(xs=r['domain'],task=x['task']))
                assert text==r['checks']
                gold[x['bug']]=[j+1 for j,v in enumerate(bits[r['probe_index']]) if v]
        for i,pid in enumerate(selected):
            r=programs[pid]
            ev=events[pid]
            assert r['domain']==[z['x'] for z in ev]
            k=r['probe_index']
            if stage=='blind':
                result=behavior.first_stage(r,ev.__getitem__,ask)
                result['probe']=behavior.probe(r,ev[k],result['rules'],ask)
                assert result==blind[pid],(stage,i,pid)
            else:
                b=gold[pid]
                assert ev[k]['failed'] and 0<len(b)<4
                result=dict(pid=pid,binding=b,scores=behavior.score(r,[dict(**behavior.card(ev[k]),applies_to=b)],ask))
                assert result==oracle[pid],(stage,i,pid)
        assert next(records,None) is None
        assert count=={'blind':38749,'oracle':1728}[stage]
        print(stage,'verified:',len(selected),'records;',count,'uncached calls')
if __name__=='__main__':
    import sys
    if not __debug__:raise RuntimeError('Do not disable assertions.')
    replay(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'data')
