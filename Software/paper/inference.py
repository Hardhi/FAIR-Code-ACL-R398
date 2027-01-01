"""Portable extraction of the controlled study's local Llama scoring callback.

This module is for inspection or use with new, complete, user-provided examples.
The released offline replay does not import torch, load a model, or call this code.
"""
def llama_callback(local_model_dir):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok=AutoTokenizer.from_pretrained(local_model_dir,local_files_only=True,trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(local_model_dir,torch_dtype=torch.bfloat16,
            local_files_only=True,trust_remote_code=False,use_safetensors=True,
            device_map={'':'cuda:0'},low_cpu_mem_usage=True).eval()
    nums=[tok.encode(str(n),add_special_tokens=False) for n in range(1,111)]
    assert all(len(k)==1 for k in nums) and len({s[0] for s in nums})==110
    numerals=[s[0] for s in nums]
    cache={}
    def ask(role,q,n):
        msg=[dict(role='system',content='you are a helpful assistant'),dict(role='user',content=q)]
        ids=tok(tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True))['input_ids']
        assert len(ids)+(0 if n else 80)<=8192 and 0<=n<=110
        k=(tuple(ids),n)
        if k in cache:return cache[k]
        with torch.inference_mode():
            x=torch.tensor([ids],device='cuda:0')
            if n:
                y=model(input_ids=x,use_cache=False,logits_to_keep=1).logits[0,-1,numerals[:n]].float().tolist()
                ans=sorted(range(n),key=lambda i:-y[i])
            else:
                torch.manual_seed(42)
                y=model.generate(input_ids=x,attention_mask=torch.ones_like(x),max_new_tokens=80,
                    pad_token_id=128009,do_sample=False,temperature=1.,top_p=1.)[0,len(ids):].tolist()
                ans='[abstain]' if y[-1] not in (128001,128009) else tok.decode(y,skip_special_tokens=True).strip()
        cache[k]=ans
        return ans
    return ask
