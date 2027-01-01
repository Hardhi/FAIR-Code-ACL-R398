"""Template-level diagnostics used for Figure 3."""
import re
def exp(t):
    t=re.sub(r"^(Does the function return the required result when |For calls where |If )",'',t);t=re.sub(r"(, is the answer correct\?|, does the implementation meet the specification\?|\?)$",'',t)
    j=re.search(r'argument (\d+)',t)[1];a='arg'+j;s=re.sub(r'(the length of )?argument \d+ ?','',t).strip()
    ln='the length of' in t
    m=re.match(r'is (below|at least) (\S+)$',s)
    if m:
        x=float(m[2]);x=str(int(x)) if x.is_integer() else str(x)
        return (f'len({a})' if ln else a)+(' < ' if m[1]=='below' else ' >= ')+x,j,'threshold'
    D={'is even':(a+' % 2 == 0','parity'),'is odd':(a+' % 2 == 1','parity'),'is negative':(a+' < 0','sign'),'is nonnegative':(a+' >= 0','sign'),'equals zero':(a+' == 0','zero'),'differs from zero':(a+' != 0','zero'),
    'contains repeated elements':('duplicate in '+a,'repetition'),'has no repetitions':('all unique in '+a,'repetition'),'has even length':(f'len({a}) % 2 == 0','parity'),'has odd length':(f'len({a}) % 2 == 1','parity'),
    'is empty':(f'len({a}) == 0','empty'),'is not empty':(f'len({a}) > 0','empty'),'contains a digit':('digit in '+a,'chars'),'contains no digits':('no digit in '+a,'chars'),'contains an uppercase character':('uppercase in '+a,'chars'),'has no capital letters':('no uppercase in '+a,'chars'),
    'includes whitespace':('space in '+a,'chars'),'is free of whitespace':('no space in '+a,'chars'),'contains a negative number':('any negative in '+a,'sign'),'contains no negative numbers':('all nonnegative in '+a,'sign'),'contains zero':('0 in '+a,'zero'),'contains no zero':('0 not in '+a,'zero'),
    'is nondecreasing':(a+' sorted ascending (ties allowed)','order'),'has a descending step':(a+' has inversion','order')}
    return (*D[s][:1],j,D[s][1])
