"""Pre-outcome public example comparator. Report agreement only, never infer failure/grade."""
import re
from guard99 import digest
from public145 import collect
ORIGINS={'question_args':'solution','question_io':'stdin','declared_io':'stdin','declared_assert':'function'}
AMB=re.compile(r'\b(?:in any order|any (?:one |valid |possible )?(?:answer|solution|order|permutation|sequence|array|string|pair|index|indices|arrangement)|several (?:answers|solutions)|multiple (?:valid |possible )?(?:answers|solutions)|one of the (?:valid |possible )?(?:answers|solutions)|more than one (?:answer|solution)|order (?:does not|doesn.t) matter|arbitrary order|different correct|case.insensitive|floating.point|relative error|absolute error|precision|round(?:ed|ing)? to|approximately|within (?:a )?tolerance)\b',re.I)
INTEGER=re.compile(r'(?:0|-?[1-9][0-9]{0,14})')
SINGLE=re.compile(r'\b(?:print|output|return|contains?)\s+(?:(?:a|an|the|one)\s+)?(?:single\s+)?(?:integer|number of|count of|minimum number|maximum number)\b',re.I)
BOOL=re.compile(r'\btrue\b.+\bfalse\b|\bfalse\b.+\btrue\b',re.I|re.S)
def scalar(mode,y):
    if type(y)!=str or not y.isascii() or len(y)>128:return None
    if mode=='stdin':y=y.strip(' \r\t\n')
    if INTEGER.fullmatch(y):return ('int',int(y))
    if mode in ('function','solution') and y in ('True','False'):return ('bool',y=='True')
    return None
def domain(q,v,visible):
    if v['origin'] not in ORIGINS or v['mode']!=ORIGINS[v['origin']]:return 'origin'
    if not v['origin'].startswith('question_'):return 'separate_metadata'
    if not visible:return 'not_recovered'
    if AMB.search(' '.join(q.split())):return 'ambiguous'
    z=scalar(v['mode'],v['y'])
    if z is None:return 'not_scalar'
    if not (SINGLE if z[0]=='int' else BOOL).search(q):return 'unspecified'
    return 'single_'+z[0]
def decide(case,q,v,visible,runs):
    # Consume normalized, already authenticated executor records only. No model reference or GT.
    state=domain(q,v,visible)
    if not state.startswith('single_'):return 'unknown'
    if type(runs)!=list or len(runs)!=2:return 'unknown'
    ok=[]
    for j,r in enumerate(runs):
        if type(r)!=dict or set(r)!={'case','input','replica','outcome','actual','truncated','isolation'}:return 'unknown'
        if type(r['replica'])!=int or r['replica']!=j or r['case']!=case or r['input']!=digest(v):return 'unknown'
        if r['outcome']!='returned' or r['truncated'] is not False or r['isolation'] is not True:return 'unknown'
        z=scalar(v['mode'],r['actual'])
        if z is None or z[0]!=state[7:]:return 'unknown'
        ok.append(z)
    if ok[0]!=ok[1] or runs[0]['actual']!=runs[1]['actual']:return 'unknown'
    return 'same_example_value' if ok[0]==scalar(v['mode'],v['y']) else 'different_example_value'
def test():
    base=dict(mode='stdin',x='0',y='3\n',origin='question_io',position=0)
    q='Print a single integer.'
    def pair(v=base,s='3'):
        return [dict(case='k',input=digest(v),replica=i,outcome='returned',actual=s,truncated=False,isolation=True) for i in range(2)]
    assert decide('k',q,base,True,pair())=='same_example_value'
    assert decide('k',q,base,True,pair(s='4'))=='different_example_value'
    truth=dict(mode='solution',x=['f','[0]'],y='True',origin='question_args',position=0)
    question='Return true if unique, false otherwise.'
    assert decide('k',question,truth,True,pair(truth,'False'))=='different_example_value'
    bad=[(q,base,False,pair()),(question,truth,True,pair(truth,'1')),('Print any valid solution.',base,True,pair())]
    for a in ['Any valid answer is allowed.','Order does not matter.','In any order.',
              'Allow relative error 1e-6.','Several solutions exist.','Floating point precision.']:
        bad.append((q+' '+a,base,True,pair(s='4')))
    for change in [dict(mode='function'),dict(origin='declared_io'),dict(y='3.0'),dict(y='3 4'),dict(y='')]:
        v=dict(base,**change)
        bad.append((q,v,True,pair(v,'4')))
    for change in [dict(outcome='timeout'),dict(outcome='exception'),dict(replica=0),dict(replica=True),
        dict(truncated=True),dict(isolation=False),dict(actual='2'),dict(input='other'),dict(case='other'),dict(grade=1)]:
        a=pair();a[1].update(change);bad.append((q,base,True,a))
    for records in [[],pair()[:1],pair()*2,pair(s='4.0'),pair(s='3\n4'),pair(s='error'),pair(s='')]:
        bad.append((q,base,True,records))
    assert all(decide('k',*z)=='unknown' for z in bad)
    return len(bad)
if __name__=='__main__':print('PASS abstentions',test())
