"""Unmodified table functions for the retained studies, extracted from the review package."""
import json, math, statistics as st, hashlib
from collections import Counter,defaultdict
from pathlib import Path
from criteria import questions
from replay import read,lines,replay
from condition_types import exp

def controlled(d,stats):
    _,tasks,program,events,blind,oracle=read(d)
    assert len(tasks)==len(oracle)==432 and len(blind)==len(program)==1296
    methods=['All','Lexical','Rotated','LLM','Controller','Oracle']
    fs=defaultdict(list)
    result=defaultdict(Counter)
    groups=defaultdict(list)
    props=defaultdict(Counter)
    pairs=[]
    final=lambda v:[s[-1] for s in v]
    for t in tasks:
        k=t['bug']
        r=program[k]
        idx=r['probe_index']
        tests=events[k]
        checks,labels=questions(dict(xs=r['domain'],task=t['task']))
        assert checks==r['checks'] and tests[idx]['failed']
        for text,got in zip(checks,blind[k]['rules']):
            want,_,prop=exp(text)
            props[prop][got==want]+=1
        target={j for j,b in enumerate(labels[idx]) if b}
        assert target=={j-1 for j in oracle[k]['binding']} and 0<len(target)<4
        irrelevant=set(range(4))-target
        bug=blind[k]
        clean=blind[t['clean']]
        before=final(bug['direct'])
        correct=final(clean['direct'])
        row={}
        for a in methods:
            z=oracle[k] if a=='Oracle' else bug['probe'][a]
            pred={j-1 for j in z['binding']}
            score=2*len(pred&target)/(len(target)+len(pred))
            fs[a].append(score)
            result[a]['exact']+=int(target==pred)
            row[a]=dict(f1=score)
            for mode in ['label','withhold']:
                new=final(z['scores'])
                if mode=='withhold':
                    new=[v if j in pred else before[j] for j,v in enumerate(new)]
                spill=sum(before[j]!=new[j] for j in irrelevant)/len(irrelevant)
                win=(sum(correct[j]-new[j] for j in target)>0 and not spill)
                result[a][mode]+=spill
                result[a][mode+'_wins']+=win
                result[a][mode+'_lowered']+=sum(before[j]>new[j] for j in target)/len(target)
                row[a][mode]=win
                if mode=='label': row[a]['spill']=spill
        groups[t['source']].append(row)
        affected={j for e,bits in zip(tests,labels) if e['failed'] for j,v in enumerate(bits) if v}
        assert affected
        for a in ['Direct','Coverage','NoHistory','FAIR','Single']:
            def values(prog):
                return final(prog['direct'] if a=='Direct' else prog['paths'][a]['scores'])
            u,v=values(clean),values(bug)
            g=sum(u[j]-v[j] for j in affected)
            path=[] if a=='Direct' else bug['paths'][a]['indices']
            assert len(set(path))==len(path)<=5
            result[a].update(detect=int(any(tests[i]['failed'] for i in path)),rank=int(g>0),tie=int(g==0),reverse=int(g<0),queries=len(path))
            row[a]=dict(rank=int(g>0))
        pairs.append(row)

    print('\nTable 3: method | macro F1, exact | Label spill, correct | Withhold spill, correct')
    for a in methods:
        r=result[a]
        print(f"{a:14} {st.mean(fs[a]):.3f} {r['exact']:3}   {r['label']/432:.1%} {r['label_wins']:3}    {r['withhold']/432:.1%} {r['withhold_wins']:3}")
    wins=sum(x['Controller']['withhold'] and not x['All']['label'] for x in pairs)
    losses=sum(x['All']['label'] and not x['Controller']['withhold'] for x in pairs)
    n=wins+losses
    print('Withhold vs All:',wins,losses,'exact McNemar p =',min(1,2*sum(math.comb(n,i) for i in range(min(wins,losses)+1))/2**n))
    print('Fig. 3: correct / total', {k:(z[True],sum(z.values())) for k,z in props.items()})
    print('Fig. 4: mean proportion lowered (Label, Withhold)',{a:tuple(round(result[a][mode+'_lowered']/432,5) for mode in ['label','withhold']) for a in methods})
    print('\nTable 8: source, n, FAIR-Code F1, Ask the LLM F1')
    for s,rows in groups.items():
        print(s,len(rows),*[f"{st.mean(r[a]['f1'] for r in rows):.3f}" for a in ['Controller','LLM']])
    print('\nTable 9 / Fig. 5: collector, found, right, tied, wrong, queries on faulty programs')
    for a in ['Direct','Coverage','NoHistory','FAIR','Single']:
        print(a,*[result[a][k] for k in ('detect','rank','tie','reverse','queries')])
    if stats:
        from paired_tests import compare
        print('Additional six tests; separate from the Withhold comparison')
        print(json.dumps(compare(pairs),indent=2))

def pilot(d):
    tests=defaultdict(dict)
    for x in lines(d/'pilot/test.jsonl'):
        tests[x['cluster']][x['variant']]=x
    assert len(tests)==30 and all(set(x)=={'base','fault','rename'} for x in tests.values())
    print('\nTable 4: evidence mode, unrelated changes, right')
    for m in ['direct','no_scope','full']:
        wrong=right=0
        for x in tests.values():
            j=x['fault']['target']
            a,b=[x[t]['scores'][m] for t in ['base','fault']]
            wrong+=a[1-j]['score']!=b[1-j]['score']
            right+=a[j]['score']>b[j]['score']
        print(m,wrong,right)

def routing(d):
    r=list(lines(d/'routing/ranks.jsonl'))
    assert len(r)==len({x['program'] for x in r})==1314
    print('\nTable 11: Hit@1, Hit@5, Hit@10, MRR (unrounded estimates)')
    for m in ['codebert','llama','graph']:
        ranks=[]
        for x in r:
            pool=set(x['graph'])
            assert set(x[m])==pool and len(x[m])==len(pool) and set(x['targets'])<=pool
            ranks.append(min(x[m].index(z)+1 for z in x['targets']))
        print(m,*[f'{st.mean(u<=k for u in ranks):.6f}' for k in [1,5,10]],f'{st.mean(1/u for u in ranks):.6f}')
    v=json.loads((d/'routing/graphcodebert_summary.json').read_bytes())
    print('GraphCodeBERT (archived aggregate only)',*[v[k] for k in ('Hit@1','Hit@5','Hit@10','MRR')])
