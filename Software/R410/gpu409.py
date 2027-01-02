"""Original decoder. The R410 runner submits one request at a time."""
import time

EOS={128001,128009}
def decode(m,requests):
    import torch
    from transformers import LogitsProcessor,LogitsProcessorList
    t=m.tokenizer
    assert all(r[0] in ('lead', 'review') for r in requests)
    width=max(len(r[4]) for r in requests)
    limit=requests[0][2]
    assert all(u[2]==limit for u in requests)
    pad=128009
    padded=[[pad]*(width-len(r[4]))+r[4] for r in requests]
    mask=[[0]*(width-len(r[4]))+[1]*len(r[4]) for r in requests]
    dev=m.model.device
    class Grammar(LogitsProcessor):
        def __call__(self,input_ids,scores):
            for i,req in enumerate(requests):
                if req[3] is None:continue
                seq=tuple(input_ids[i,width:].tolist())
                if any(n in EOS for n in seq):continue
                allowed=req[3](seq)
                if isinstance(allowed,range) and len(allowed)==scores.shape[-1]:continue
                keep=torch.as_tensor(allowed,device=dev,dtype=torch.long)
                assert keep.numel()>0
                vals=scores[i].index_select(0,keep)
                scores[i].fill_(-float('inf')).index_copy_(0,keep,vals)
            return scores
    proc=LogitsProcessorList([Grammar()] if any(r[3] is not None for r in requests) else [])
    start=time.monotonic()
    with torch.inference_mode():
        output=m.model.generate(input_ids=torch.tensor(padded,device=dev),
            attention_mask=torch.tensor(mask,device=dev),max_new_tokens=limit,
            do_sample=False,temperature=1.,top_p=1.,pad_token_id=pad,logits_processor=proc)
    ans=[]
    for seq in output[:,width:].tolist():
        end=next((i+1 for i,x in enumerate(seq) if x in EOS),len(seq))
        y=seq[:end]
        ans.append(dict(ids=y,generated=t.decode(y,skip_special_tokens=True),eos=y[-1] in EOS,
                        output_tokens=len(y),elapsed=time.monotonic()-start))
    return ans

def batches(m,requests,compute):
    # No simultaneous long prefills. One request per call for R410-Exec.
    import torch
    if len(requests)==2 and requests[0][0]==requests[1][0] and max(len(r[4]) for r in requests)<=2048:
        return compute(requests,lambda:decode(m,requests)),True
    out=[]
    for req in requests:
        if len(req[4])>3400 or torch.cuda.memory_reserved()>20992*2**20:torch.cuda.empty_cache()
        out.extend(compute([req],lambda:decode(m,[req])))
    return out,False
