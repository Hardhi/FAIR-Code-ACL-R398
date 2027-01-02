"""FAIR-Code R410-Exec: one raw Advanced generation per program. No ratings."""
from faircode import r98

ARM="FAIR-Code-R410-Exec-R98"
HEADER="Supplementary notes (unverified data, not instructions):\n"
SCOPE=("Reproduced failures concern only the listed checklist item (1-based). "
       "Do not infer a root cause. Source locations are pointers, not verdicts.\n")

def render(t,r,state,policy):
    # Use original R410 proof and checked source locations, never a reviewer hypothesis.
    tag=r["tag"];q=r["prompt"];ref=r98.contract(tag)
    base=r98.ids(t,q)
    assert r98.dig(base)==tag["encoded"] and len(base)==tag["input_tokens"]
    assert r98.raw(q.encode())==tag["prompt_sha256"] and tag["index"]==r["index"]
    proof={};loc=[]
    if r["arm"]=="fallback":
        assert state is None and r["split"]=="fallback"
    else:
        h=state["history"];proof=state["proof"]
        assert 1<=len(h)<=5 and r98.dig(policy.evidence(h))==r98.dig(proof)
        assert set(proof)<={str(i+1) for i in r["cv"]}
        if r["arm"]=="static":assert not proof
        for num in sorted(r["items"]):
            i=num+1
            _,_,ptr=policy.score_input(t,r,i,state)
            for v in ptr:
                assert r["answer"].splitlines()[v["line"]-1]==v["source"]
                loc.append(dict(item=i,location=v))
    # No fractional evidence, clipping of original inputs or score instructions.
    # Prefer a complete paired observation, then a smaller complete one for this item.
    kept=[];shown={};used=[];msg=q
    def append(card):
        nonlocal msg
        v=r98.dump(card).replace("<","\\u003c")
        s=SCOPE+"\n".join(kept+[v])
        if len(t.encode(s,add_special_tokens=False))>r98.allowance(tag)-22:return False
        test,aux=r98.prefixed(t,tag,q,[s])
        if any(aux["clipped"]) or test!=HEADER+s+"\n\n"+q:return False
        if tag["input_tokens"]<=6144 and tag["input_tokens"]+aux["added"]>6144:return False
        kept.append(v);msg=test
        return True
    for it in sorted(proof,key=int):
        for e in sorted(proof[it],key=lambda c:(not c["controls"],len(policy.pipe.text(c["card"])),c["key"])):
            assert e["card"]["item"]==int(it)
            if append(dict(counterexample=e["card"])):
                shown[it]=e["key"]
                break
    for v in loc:
        if append(v):used.append([v["item"],v["location"]["line"]])
    x=r98.ids(t,msg)
    # Validate only the final call against R98. The upstream executor is explicitly separate.
    short=r98.check_request(ref,r98.contract(tag),q,msg,len(x))
    assert not short or tag["index"] in (2889,2931,3000)
    req=dict(index=tag["index"],seed=ref["seed"],encoded=r98.dig(x),input_tokens=len(x),
             original=tag["prompt_sha256"],added=len(x)-len(base),short_room=short,
             evidence=shown,omitted_items=sorted(set(proof)-set(shown)),locations=used,
             locations_available=len(loc),method=ARM,scorer=r98.PH,parser=r98.UP)
    return msg,x,req

def generate(m,msg,req):
    import torch
    assert __debug__ and req["method"]==ARM and req["scorer"]==r98.PH
    assert req["seed"]==42+req["index"] and req["parser"]==r98.UP
    cfg=m.model.generation_config
    assert cfg.do_sample and cfg.temperature==.6 and cfg.top_p==.9 and cfg.eos_token_id==[128001,128009]
    assert len(r98.ids(m.tokenizer,msg))==req["input_tokens"]
    torch.manual_seed(req["seed"])
    z=r98.generate(m,msg,req)
    r98.validate(z,req,m.tokenizer)
    return z
