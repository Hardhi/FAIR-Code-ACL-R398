"""Scripted probes only. Does not execute any submitted code or load a model."""
from types import SimpleNamespace
import json
import run410, check410, public145, observe150, contract99
from faircode import r98
from pathlib import Path
from unittest.mock import patch
import routing371 as routing, clauses, flat107, parse377

FIXTURE = Path(__file__).resolve().parents[2] / 'Data/examples/lucky.json'

def example():
    r = json.loads(FIXTURE.read_bytes())
    assert r['answer'] == 's = input().strip()\nprint(len(s))'
    assert r['problem'] == ('Read a lucky number with 1 to 9 digits, all 4 or 7. '
                            'Print its 1-based rank among all lucky numbers in increasing order.')
    prompt = 'Rate each of these ten criteria from 1 to 10.\n' + r98.dump(r)
    r.update(prompt=prompt, group='synthetic', tag=dict(index=0, prompt_sha256=r98.raw(prompt.encode())))
    pid, q, code = r['pid'], r['problem'], r['answer']
    regions = routing.structural_wrsg(code, pid, 'python')['regions']
    # Only for this fixture: illustrative features in place of a trained encoder.
    for i, reg in enumerate(regions):
        reg['v76_combined'] = i
    def boundary(flag):
        return routing.obligation_routes(pid, q, regions, flag)['O_BOUNDARY']['ranked_regions']
    spans = routing.route(dict(code=code, question=q, language='python', checks=r['checks'], pid=pid),
                          dict(full=boundary(True), lexical=boundary(False)))
    return r, dict(index=0, group=r['group'], prompt=r['tag']['prompt_sha256'],
                   checks=r98.dig(r['checks']), code=r98.raw(code.encode()), routes=spans)

class Tokenizer:
    def encode(self,s,**kwargs):return list(map(ord,s))
    def decode(self,tokens,**kwargs):return ''.join(chr(x) for x in tokens if x!=128009)
    def apply_chat_template(self,chat,**kwargs):return chat[-1]['content']
    def __call__(self,seq,**kwargs):
        return SimpleNamespace(input_ids=[SimpleNamespace(tolist=lambda:self.encode(seq[0]))])

def fixture(mode):
    r,z=example()
    r.update(index=0,items={0:'Correctness Verification',1:'Maintainability'},cv=[0],arm=mode,
             z=z,probes=[],split='development' if mode=='typed' else 'evaluation')
    r['checks'][1]='Does the program use clear names?'
    if mode=='public':
        r.update(answer='def f(n): return n',problem='Check whether a string is valid.',source='mbpp')
        r['checks'][0]='Does the function return the opposite result?'
        r['probes'],_=public145.collect('mbpp',r['problem'],
            dict(input=["assert f('No') == 'Yes'", "assert f('Yes') == 'No'"],is_assert=True,output=None),r['answer'])
        assert len(r['probes'])==2
        z['code']=r98.raw(r['answer'].encode())
        z['routes']['full']=[[[1,1]] for _ in r['checks']]
    if mode=='typed':r['active']=True
    z['checks']=r98.dig(r['checks'])
    t=Tokenizer()
    tag=r['tag']
    tag.update(source=r.get('source','synthetic'),input_tokens=len(t.encode(r['prompt'])),
               encoded=r98.dig(t.encode(r['prompt'])))
    def scripted(m,requests,compute):
        (kind,q,limit,allowed,tokens,index),=requests
        if kind=='lead':
            answer='When x is zero, expect zero instead of one. | partial'.ljust(limit)
            seq=t.encode(answer)
        else:
            assert kind=='review'
            body=json.loads(q.split('\n',1)[1])
            if mode=='typed':answer='RAW 4' if not body['verified_history'] else 'RAW 7'
            else:answer=body['actions'][0]
            seq=t.encode(answer)+[128009]
        return [dict(ids=seq,generated=answer,eos=kind=='review',output_tokens=len(seq))],False
    def once(packet):
        if mode=='typed':v=dict(actual='1\n',lines=[1,2],edges=[[1,2]])
        else:
            assert mode=='public'
            v=dict(actual=packet['input'][1][1:-1],lines=[1],edges=[])
        return dict(v,status='RETURNED',packet_sha256=r98.raw(json.dumps(packet,sort_keys=True).encode()))
    def finish(m,msg,req):
        assert msg.endswith(r['prompt']) and req['seed']==42 and 0<=req['added']<=256
        assert req['encoded']==r98.dig(r98.ids(t,msg)) and req['scorer']==r98.PH
        return dict(generated="Comprehensive Score: 9",eos=True,output_tokens=6)
    model=SimpleNamespace(tokenizer=t)
    with patch.object(run410.gpu409,'batches',scripted),patch.object(run410.sandbox,'once',once), \
            patch.object(run410.advanced410,'generate',side_effect=finish) as final:
        out=run410.process(model,r)
        assert final.call_count==1 and out['generated']=='Comprehensive Score: 9'
        state=out['controller']
        assert state['lead_meta']['recovered']
        req=out['calls'][-1]['request']
        assert [c['kind'] for c in out['calls']]==['lead']+['review']*len(state['history'])+['advanced']
        assert set(req['evidence'])|set(req['omitted_items'])==set(state['proof'])
        if mode=='static':assert not state['proof'] and not out['probes']
        else:
            assert set(state['proof'])=={'1'} and all(len(p['replicas'])==2 for p in out['probes'])
            if mode=='public':assert 'second_observation' in state['proof']['1'][0]['card']
        bare={k:r[k] for k in ('index','tag','prompt','group')}
        fallback=run410.process(model,dict(bare,arm='fallback',split='fallback'))
        assert len(fallback['calls'])==1 and not fallback['probes'] and final.call_count==2
        assert final.call_args.args[1]==r['prompt'] and not fallback['calls'][0]['request']['added']

def main():
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    assert clauses.negatives()==dict(positive=5,negative=24)
    assert parse377.UPSTREAM==r98.UP and parse377.selftest() and flat107.test()
    routing.rank.test()
    assert r98.selftest()==12
    check410.tests()
    assert public145.test() and observe150.test()
    fixture('public')
    fixture('static')
    key=r98.dig(example()[0]['problem'])[:12]
    mapping=contract99.cx.STD_MAPPING
    assert key not in mapping
    mapping[key]='lucky'
    try:fixture('typed')
    finally:del mapping[key]
    print('R410 synthetic checks passed: Advanced bridge, fallback, static, public pair, typed, single uncapped generation.')

if __name__=='__main__':main()
