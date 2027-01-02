from logic410 import *


def tests():

    r=dict(cv=[0],answer='def f(s): return s',arm='public',source='mbpp',problem='Check whether a string is valid.')
    def event(val,y,z,n=1):
        x=['f',repr([val])]
        e=dict(key=dig([x,y]),expected=repr(y),actual=repr(z),lines=[1],edges=[],state='OUTPUT_MISMATCH')
        return dict(round=n,item=1,event=e,input=x,state=e['state'],links={},origin='declared_assert')
    def proof(q,h):
        return relate(dict(r,checks=[q]),h)
    a=event('a','Yes','No');b=event('b','No','Yes',2)
    q='Does the solution correctly handle all valid inputs'
    for tail in ['?',', including corner cases and extreme conditions?',', especially boundary values?']:
        assert proof(q+tail,[a])
    for tail in [' only if sorted?',', except short strings?',', including edge cases when sorted?',
                 ' under a time bound?',', excluding negative values?','? Should OR replace AND?']:
        assert not proof(q+tail,[a,b])
    c='Does the code correctly handle an empty string?'
    assert not proof(c,[a]) and proof(c,[event('',4,2)])
    case=event('a','Red','red')
    assert proof(q+'?',[case]) and not proof(c,[case])
    ix='Does the function return the opposite result?'
    assert not proof(ix,[a]) and not proof(ix,[a,event('aa','Yes','No')])
    assert not proof(ix,[a,dict(b,item=2)]) and not proof(ix,[a,dict(b,input=a['input'])])
    assert proof(ix,[a,b])['1'][0]['card']['second_observation']['expected']==repr('No')
    assert proof(ix,[b,a])
    assert not proof(ix,[a,dict(b,state='UNKNOWN')])
    assert not proof(ix,[a,dict(b,event=dict(b['event'],lines=[]))])
    assert not proof('Should the function return the opposite result?',[a,b])
    for bad in ['Why does the operator cause an error?','Does the program use constant memory?',
                'Did an invalid index cause a syntax error?','Could the code be shorter?']:
        assert not proof(bad,[a,b])
    delta='Why is every element decremented by 2?'
    d=event('a',[4,7],[2,5]);e=event('b',[8,9],[6,7])
    assert proof(delta,[d,e]) and not proof(delta,[d,event('c',[8,9],[6,8])])
    assert not proof(delta,[d]) and not proof(delta,[d,dict(e,origin='question_args')])
    good=dict(b,state='PASS',event=dict(b['event'],actual=b['event']['expected'],state='PASS'))
    assert len(proof(q+'?',[a,good])['1'])==1
    v=dict(x='3\n1 2 3',y='6',origin='declared_io',mode='stdin')
    sr=dict(problem='Return a single integer.\nInput:\n3\n1 2 3\nOutput:\n6',probes=[v],source='debug')
    exc=dict(status='EXCEPTION',actual='ValueError',lines=[1])
    assert gate(sr,v) is None and assess(sr,v,[exc,exc])[0]=='EXCEPTION'
    assert assess(dict(sr,problem='Return a single integer.'),v,[exc,exc])[0]=='UNKNOWN'
    assert assess(dict(sr,problem=sr['problem']+'7'),v,[exc,exc])[0]=='UNKNOWN'
    assert assess(dict(sr,problem='Print any valid solution.\n'+sr['problem']),v,[exc,exc])[0]=='UNKNOWN'
    assert assess(sr,v,[exc,dict(exc,actual='KeyError')])[0]=='UNKNOWN'
    assert gate(sr,dict(v,x='1 2 3'))
    print('R410_BEHAVIOR_CONTROLS_OK',flush=True)
