"""Optional. The original six paired tests, with their fixed seeds and Holm family."""
import math, numpy as np
def paired(a,b,kind,idx):
    delta=np.asarray(a,dtype=np.float64)-np.asarray(b,dtype=np.float64)
    n=len(delta);rng=np.random.default_rng(392+idx)
    boots=[];hits=0
    plus=int((delta>0).sum());minus=int((delta<0).sum())
    for _ in range(100):
        boots.extend(delta[rng.integers(0,n,(100,n))].mean(axis=1).tolist())
        flips=rng.integers(0,2,(100,n))*2-1
        hits+=int((abs((delta*flips).sum(axis=1))>=abs(delta.sum())-1e-10).sum())
    m=plus+minus
    p=min(1.,2*sum(math.comb(m,i) for i in range(min(plus,minus)+1))/2**m) if kind=='rank' else (1+hits)/10001
    return dict(n=n,mean=float(delta.mean()),ci95=np.percentile(boots,[2.5,97.5]).tolist(),positive=plus,negative=minus,p=p)
def compare(metrics):
    tests=[]
    for i,(v,a,b) in enumerate([('rank','FAIR','Coverage'),('rank','FAIR','NoHistory'),('rank','FAIR','Single'),('f1','Controller','LLM'),('f1','Controller','Lexical'),('spill','Controller','All')]):
        def get(u):return [r[u][v] for r in metrics]
        tests.append(dict(outcome=v,left=a,right=b,**paired(get(a),get(b),v,i)))
    greatest=0.
    for j,t in enumerate(sorted(tests,key=lambda x:x['p'])):
        greatest=max(greatest,min(1.,t['p']*(6-j)));t['holm']=greatest
    return tests
