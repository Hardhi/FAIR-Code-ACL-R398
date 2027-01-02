"""Portable, single-owner R410 inference for trusted, label-free study inputs."""
import argparse,sys,json,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from common410 import check_row, guard99, pipe, dig
from faircode import r98
import advanced410
import method as policy
import gpu409
import isolated396 as sandbox

def process(m,r):
    """One R98 Advanced score request per program, with no numeric scoring arm."""
    tag=r['tag']
    assert type(r['index']) is int and 0<=r['index']==tag['index']
    assert tag['source']==r.get('source',tag['source'])
    assert r98.raw(r["prompt"].encode())==tag['prompt_sha256']
    if r["arm"]=="fallback":
        assert r["split"]=="fallback"
        assert set(r)=={"index","tag","prompt","split","arm","group"}
    else:
        check_row(r)
    index=r['index']
    t=m.tokenizer
    calls=[]
    def ask(kind,q,limit,allowed):
        assert kind in ('lead','review')
        assert limit=={'lead':128,'review':64}[kind]
        tokens=r98.ids(t,q)
        assert 0<len(tokens)<=8192-limit
        results,batched=gpu409.batches(m,[(kind,q,limit,allowed,tokens,index)],lambda req,compute:compute())
        result,=results
        assert not batched
        calls.append(dict(kind=kind, encoded=r98.dig(tokens), input_tokens=len(tokens), result=result))
        seq = result['ids']
        assert 0 < len(seq) == result['output_tokens'] <= limit
        assert result['eos'] == (seq[-1] in (128001,128009)) and (result['eos'] or len(seq)==limit)
        assert result['generated'] == t.decode(seq, skip_special_tokens=True)
        if allowed:
            for i, token in enumerate(seq):
                assert token in allowed(tuple(seq[:i]))
        return result['generated'], not result['eos']
    probes=[]
    def execute(packet):
        assert len(probes)<5 and packet['case']==r['pid'] and packet['code']==r['answer']
        assert set(packet)=={'code','case','mode','input'}
        with ThreadPoolExecutor(max_workers=2) as pool:
            pair = list(pool.map(sandbox.once, [packet,packet]))
        tag = r98.raw(json.dumps(packet,sort_keys=True).encode())
        assert all(a['packet_sha256']==tag for a in pair)
        probes.append(dict(digest=tag, replicas=pair))
        return pair
    state=None if r["arm"]=="fallback" else policy.review(t,r,ask,execute)
    if state is not None:
        assert len(probes)<=len(state["history"])<=5
        assert len(calls)==1+len(state["history"])
        assert len({a["event"]["key"] for a in pipe.proved(state["history"])})==len(pipe.proved(state["history"]))
        assert r['arm']!='static' or not probes
        assert r['arm']!='public' or bool(probes)==bool(policy.eligible_cases(r)[0])
    msg,_,request=advanced410.render(t,r,state,policy)
    z=advanced410.generate(m,msg,request)
    calls.append(dict(kind="advanced",request=request,result=z))
    return dict(**tag,split=r["split"],path=r["arm"],controller=state,
                method=advanced410.ARM,generated=z["generated"],eos=z["eos"],
                generated_tokens=z["output_tokens"],calls=calls,probes=probes)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',type=Path,required=True)
    p.add_argument('--scorer',choices=('advanced',),default='advanced')
    p.add_argument('--inputs',type=Path,required=True,help='Local JSON Lines of preprocessed, trusted rows')
    args=p.parse_args()
    if not __debug__ or sys.platform!='linux' or os.geteuid()==0:
        p.error('Requires non-root Linux with assertions enabled.')
    assert args.model.is_dir() and args.inputs.is_file()
    assert sandbox.sandboxcheck()==4
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        p.error('Select a BF16-capable CUDA device.')
    t = AutoTokenizer.from_pretrained(args.model,local_files_only=True,trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(args.model,local_files_only=True,trust_remote_code=False,
        use_safetensors=True,torch_dtype=torch.bfloat16,device_map={'':'cuda:0'},low_cpu_mem_usage=True).eval()
    cfg = model.generation_config
    assert cfg.do_sample and cfg.temperature==0.6 and cfg.top_p==0.9 and cfg.eos_token_id==[128001,128009]
    m = SimpleNamespace(tokenizer=t,model=model)
    seen=set()
    with args.inputs.open(encoding='utf-8') as src:
        for line in src:
            row=guard99.strict(line)
            assert set(row)<={'index','source_id','tag','source','group','problem','prompt','pid',
                'answer','checks','items','cv','z','arm','probes','options','active','split'}
            assert row['index'] not in seen and all(str(int(i))==i for i in row.get('items',{}))
            seen.add(row['index'])
            if row['arm']!='fallback':
                row['items']={int(k):v for k,v in row['items'].items()}
            print(r98.dump(process(m,row)),flush=True)
    assert seen

if __name__=='__main__':
    main()
