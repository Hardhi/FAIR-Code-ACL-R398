"""R410 evaluator: original reviewed methods with the Table 5 split contract."""
from common410 import *
from logic410 import *
from behavior409 import offer
from logic409 import feedback
from pipeline import eligible,routes,text,draft_ok,target,proved,encode,language,wire,describe,edit,parse,expected,sandbox
from logic409 import newlead,old,action
from common410 import check_row
def static_next(r,view,h,seen):
    work=[]
    for i,cfg in view.items():
        past=[a for a in h if a['item']==i]
        available={n:v['x'] for n,v in enumerate(r['probes'],1) if n not in seen} if i-1 in r['cv'] else {}
        ids_,info=offer(cfg['question'],available,past)
        if not ids_:
            if not past:work.append(((3,i),i,[],{}))
            continue
        # Budget is a ceiling. Do not spend all five turns on indistinguishable tests.
        # First fallback after a miss/pass remains open even if the extractor found no new tag.
        outstanding=info['mode']=='test_unbound_failure'
        if len(past)>=2 and not any(info['rank']):continue
        if str(i) in pipe.evidence(h) and not info['rank'][1]:continue
        priority=0 if info['rank'][0] else 1 if not past else 2
        work.append(((priority,-int(outstanding),len(past),i),i,ids_,info))
    return min(work,key=lambda w:w[0])[1:] if work else None

def static_review(t,r,ask,execute):
    check_row(r);assert r['arm']=='static' and not r['probes']
    info={}
    ask2=newlead(ask,info)
    view=old.anchors(r)
    lead,_=ask2('lead',old.lead_prompt(t,r,view),128,None)
    h=[];seen=set()
    while len(h)<5:
        target=static_next(r,view,h,seen)
        if not target:break
        i,cases,context=target
        n,l,hyp=action(t,r,view,i,cases,context,h,lead or None,ask)
        a=dict(round=len(h)+1,state='UNKNOWN',links={},item=i,line=l,case=n,
               status='public' if n else 'inspect',reason='no_independent_oracle',
               syntax=dict(view[i]['anchors'])[l],decision=context,eligible=len(cases))
        if n is None:
            a['hypothesis_only']=hyp
            if i-1 not in r['cv']:a['reason']='structural_check'
        else:
            assert n in cases and n not in seen and i-1 in r['cv']
            seen.add(n)
            v=r['probes'][n-1];x=v['x']
            assert not guard99.safety(r['answer'],'stdin' if v['mode']=='stdin' else 'assert')
            packet=dict(case=r['pid'],mode=v['mode'],code=r['answer'],input=x)
            pair=execute(packet)
            state,reason=old.assess(r,v,pair)
            a.update(state=state,reason=reason,input=x,origin=v['origin'])
            if state!='UNKNOWN':
                e=dict(key=dig([packet,v['y']]),state=state,expected=v['y'],actual=pair[0]['actual'],
                       lines=pair[0]['lines'],edges=pair[0]['edges'])
                a.update(event=e,links=bind(r,x,e))
        a['feedback']=feedback(a)
        h.append(a)
    return dict(lead='usable' if lead else 'cut' if info['raw_cut'] else 'abstain',lead_meta=info,
                history=h,proof=pipe.evidence(h))

def review(t,r,ask,execute):
    check_row(r)
    info={}
    ask2=newlead(ask,info)
    if r['arm']=='typed':
        result=typed(r,r['z'],t,ask2,execute,j.language.Unique(t))
        return dict(result,lead_meta=info)
    if r['arm']=='static':return static_review(t,r,ask,execute)
    allowed,rejected=eligible_cases(r)
    view=old.anchors(r)
    lead,_=ask2('lead',old.lead_prompt(t,r,view),128,None)
    h=[];seen=set()
    while len(h)<5:
        target=next_action(r,view,h,seen,allowed)
        if not target:break
        i,cases,context=target
        n,l,hyp=action(t,r,view,i,cases,context,h,lead or None,ask)
        a=dict(round=len(h)+1,state='UNKNOWN',links={},item=i,line=l,case=n,
               status='public' if n else 'inspect',reason='no_independent_oracle',
               syntax=dict(view[i]['anchors'])[l],decision=context,eligible=len(cases))
        if n is None:
            a['hypothesis_only']=hyp
            if i-1 not in r['cv']:a['reason']='structural_check'
        else:
            assert n in allowed and n in cases and n not in seen and i-1 in r['cv']
            seen.add(n)
            v=r['probes'][n-1];x=v['x']
            assert not guard99.safety(r['answer'],'stdin' if v['mode']=='stdin' else 'assert')
            packet=dict(case=r['pid'],mode=v['mode'],code=r['answer'],input=x)
            pair=execute(packet)
            state,reason=assess(r,v,pair)
            a.update(state=state,reason=reason,input=x,origin=v['origin'])
            if state!='UNKNOWN':
                e=dict(key=dig([packet,v['y']]),state=state,expected=v['y'],actual=pair[0]['actual'],
                       lines=pair[0]['lines'],edges=pair[0]['edges'])
                a.update(event=e)
        h.append(a)
        relate(r,h)
        for z in h:
            z['feedback']=prior.feedback(z) if z['state'] not in pipe.F else guidance(r,z['item'],h)['need']
    return dict(lead='usable' if lead else 'cut' if info['raw_cut'] else 'abstain',lead_meta=info,
                history=h,proof=evidence(h),quarantined=rejected)
