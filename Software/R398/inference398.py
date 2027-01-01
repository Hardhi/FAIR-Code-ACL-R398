"""Original R398 inference function without the machine-specific scheduler."""
import time
from faircode import r98
from faircode.r98 import dig

def infer(m,t,kind,q,limit,allowed,tokens,index):
    import torch
    if kind=='lead':return r98.draft(m,q,limit)
    if kind.startswith('advanced'):
        torch.manual_seed(42+index)
        return r98.generate(m,q,dict(input_tokens=len(tokens),encoded=dig(tokens)))
    x=r98.encode(t,q).to(m.model.device)
    start=time.monotonic()
    with torch.inference_mode():
        if kind=='numeric':
            keys=[t.encode(str(i),add_special_tokens=False) for i in range(1,11)]
            assert all(len(u)==1 for u in keys)
            out=m.model(**x,use_cache=False)
            scores=out.logits[0,-1,[k[0] for k in keys]].float().tolist()
            return dict(logits=scores,elapsed=time.monotonic()-start)
        assert kind=='review'
        def restrict(batch,seq):
            assert batch==0
            return allowed(tuple(seq[len(tokens):].tolist()))
        y=m.model.generate(**x,max_new_tokens=limit,do_sample=False,temperature=1.,top_p=1.,
            prefix_allowed_tokens_fn=restrict,pad_token_id=128009)[0,len(tokens):].tolist()
    return dict(ids=y,output_tokens=len(y),generated=t.decode(y,skip_special_tokens=True),
                eos=y[-1] in (128001,128009),elapsed=time.monotonic()-start)
