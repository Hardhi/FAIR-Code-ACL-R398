"""R344 distinct action grammar and R347b behavior features. No access to outcomes."""
import re, functools
import typed340 as typed
import flat107 as flat
class Unique(typed.Language):
    def raw_tokens(self,f,x):
        text=flat.encode(f,x);tokens=self.enc('RAW ')
        if f in ('reverse','strings','word','hello','insert','abba','qaq','clearDigits','minimizeStringValue','lucky','findLatestTime'):
            for ch in text:tokens+=self.enc(ch)
        else:
            for i,field in enumerate(text.split()):tokens+=self.enc((' ' if i else '')+field)
        return tokens
    def options(self,f,anchor,seen,edit_required):
        raw=self.grammar(f,None)
        excluded={self.raw_tokens(f,x) for x in seen}
        prefixes={z[:i] for z in excluded for i in range(len(z)+1)}
        trie={}
        def insert(tokens):
            b=trie
            for u in tokens:b=b.setdefault(u,{})
            b[128009]={}
        if anchor is not None:
            for v in typed.edits(f,anchor):
                ctx=(seen,typed.wire.describe(f,anchor))
                status,y=typed.edit.decode(v,False,ctx,f,typed.wire,typed.parse)
                if status=='edit':insert(self.enc(v))
        forced=edit_required and bool(trie)
        insert(self.enc('STOP'))
        @functools.lru_cache(200)
        def possible(prefix):
            # Legal RAW continuations are pruned if all possible completions are repeats.
            if forced or (prefix and prefix[0]!=self.enc('RAW ')[0]):return ()
            return tuple(a for a in raw(prefix) if
                (a==128009 and prefix not in excluded) or
                (a!=128009 and (prefix+(a,) not in prefixes or possible(prefix+(a,)))))
        def fn(prefix):
            b=trie
            for u in prefix:b=b.get(u,{})
            usable=sorted(set(b).union(possible(prefix)))
            assert usable
            return usable
        return fn,forced
def dimensions(f,x):
    """These are input properties, NOT proofs that a branch ran or a fault was found."""
    kind=typed.wire.schema(f);w=flat.encode(f,x).split()
    z={}
    if kind in ('vector','vector_scalar','stdin_counted'):
        a=list(map(int,w))
        if kind=='vector_scalar':
            t=a.pop()
            z.update(parameter_gt_one=t>1,parameter_le_one=t<=1)
        z.update(inversion=any(i>j for i,j in zip(a,a[1:])),repeated=len(set(a))<len(a),
                 mixed_repeat=1<len(set(a))<len(a),tiny=len(a)<=2,at_least_three=len(a)>=3)
    elif kind=='scalar':
        t=int(w[0])
        z.update(halfway=t%10==5,just_below=t%10==4,just_above=t%10==6,endpoint=t in (0,100))
    elif kind=='scalars_suffix':
        lo,hi,k=map(int,w[:3]);s=w[-1]
        z.update(lower_suffix=str(lo).endswith(s),upper_suffix=str(hi).endswith(s),
                 point=lo==hi,spans_digits=len(w[1])>len(w[0]),wide=hi-lo>10)
    elif kind=='node_queries':
        z.update(several=len(w)>3,one=len(w)==3,to_end=str(int(w[0])-1) in w[2::2],
                 reuse_source=len(set(w[1::2]))<len(w[1::2]))
    else:
        s=w[0]
        if f in ('minimizeStringValue','findLatestTime'):z.update(two_missing=s.count('?')>=2,one_missing=s.count('?')==1)
        if f=='clearDigits':z.update(several_digits=sum(c.isdigit() for c in s)>=2,adjacent_digits=bool(re.search('[0-9]{2}',s)))
        if f=='word':z.update(equal_case=sum(c.isupper() for c in s)*2==len(s),upper_majority=sum(c.isupper() for c in s)*2>len(s))
        if len(w)==2:z.update(reversed_equal=s==w[1][::-1],identical=s==w[1])
        z.update(tiny=len(s)<=2,at_least_three=len(s)>=3,repeated=len(set(s))<len(s),palindrome=s==s[::-1])
    return z
