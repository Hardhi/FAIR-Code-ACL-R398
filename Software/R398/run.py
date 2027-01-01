"""Portable R398 runner for local, trusted study inputs only. No downloads or automatic retries."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
from types import SimpleNamespace
import sys

from demo import example
from diagnostic import diagnostic
from faircode import r98
from guard99 import strict
from inference398 import infer
import contract99
import isolated396 as sandbox
import language
import parse377
import pipeline as pipe

def validate_row(r, z):
    assert r['active'] is True and 1 <= len(r['cv']) <= 2
    assert len(set(r['cv'])) == len(r['cv'])
    assert all(type(i) is int and 0 <= i < 10 for i in r['cv'])
    assert type(r['tag']['index']) is int and r['tag']['index'] >= 0
    assert contract99.eligible(r), 'Not in the supported domain'
    pipe.routes(r, z)

def process(m, r, z):
    validate_row(r, z)
    t = m.tokenizer
    index = r['tag']['index']
    original = r98.ids(t, r['prompt'])
    assert len(original) == r['tag']['input_tokens'] and r98.dig(original) == r['tag']['encoded']
    calls = []
    def ask(kind, q, limit, allowed):
        tokens = r98.ids(t, q)
        assert 0 < len(tokens) <= 8192-limit
        result = infer(m, t, kind, q, limit, allowed, tokens, index)
        calls.append(dict(kind=kind, encoded=r98.dig(tokens), input_tokens=len(tokens), result=result))
        if kind == 'numeric':
            values = result['logits']
            assert len(values) == 10 and all(map(math.isfinite, values))
            return values.index(max(values))+1
        seq = result['ids']
        assert 0 < len(seq) == result['output_tokens'] <= limit
        assert result['eos'] == (seq[-1] in (128001,128009)) and (result['eos'] or len(seq)==limit)
        assert result['generated'] == t.decode(seq, skip_special_tokens=True)
        if allowed:
            for i, token in enumerate(seq):
                assert token in allowed(tuple(seq[:i]))
        if kind.startswith('advanced'):
            r98.validate(result, dict(input_tokens=len(tokens)), t)
        return result['generated'], not result['eos']
    probes = []
    def execute(packet):
        with ThreadPoolExecutor(max_workers=2) as pool:
            pair = list(pool.map(sandbox.once, [packet,packet]))
        tag = r98.raw(json.dumps(packet,sort_keys=True).encode())
        assert all(a['packet_sha256']==tag for a in pair)
        probes.append(dict(digest=tag, replicas=pair))
        return pair
    state = pipe.run_one(r,z,t,ask,execute,language.Unique(t))
    assert len(probes) <= len(state['history']) <= 5
    items = pipe.score_items(r,state['proof'],ask)
    q, shown = pipe.bridge(t,r,state['proof'])
    scores = {}
    if shown:
        for kind, msg in [('advanced_control',r['prompt']),('advanced_scoped',q)]:
            output, cut = ask(kind,msg,2048,None)
            scores[kind] = dict(diagnostic(output),cut=cut)
    return dict(index=index, pid=r['pid'], controller=state, items=items, shown=shown,
                scores=scores, calls=calls, probes=probes)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',type=Path,required=True,help='Local Meta-Llama-3-8B-Instruct directory')
    p.add_argument('--inputs',type=Path,help='Trusted JSONL with row and route per record. Default: synthetic test.')
    args = p.parse_args()
    if not __debug__ or sys.platform!='linux' or os.geteuid()==0:
        p.error('Requires non-root Linux with assertions enabled.')
    assert args.model.is_dir() and parse377.UPSTREAM==r98.UP and parse377.selftest()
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
    if args.inputs:
        seen = set()
        with args.inputs.open(encoding='utf-8') as source:
            for line in source:
                rec = strict(line)
                assert set(rec)=={'row','route'}
                r,z = rec['row'],rec['route']
                index = r['tag']['index']
                assert index not in seen
                seen.add(index)
                print(r98.dump(process(m,r,z)),flush=True)
        assert seen, 'Empty input'
    else:
        r,z = example()
        r['active'] = True
        tokens = r98.ids(t,r['prompt'])
        r['tag'].update(source='synthetic',input_tokens=len(tokens),encoded=r98.dig(tokens))
        key = r98.dig(r['problem'])[:12]
        assert key not in contract99.cx.STD_MAPPING
        contract99.cx.STD_MAPPING[key] = 'lucky'
        try:
            print(r98.dump(dict(synthetic=True, result=process(m,r,z))),flush=True)
        finally:
            del contract99.cx.STD_MAPPING[key]

if __name__ == '__main__':
    main()
