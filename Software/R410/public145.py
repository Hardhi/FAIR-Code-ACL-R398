"""Blind, literal-only public witnesses. No model, code execution or private reference."""
import ast,re,math,json
from guard99 import digest,safety
from collections import Counter

class Reject(Exception):pass
def need(v):
    if not v:raise Reject()

def simple(v,d=0):
    if d>5:return False
    if type(v)==int:return abs(v)<=10**15
    if type(v)==bool:return True
    if type(v)==str:return len(v)<=512 and v.isascii() and v.isprintable()
    if type(v) in (tuple,list):return len(v)<=128 and all(simple(z,d+1) for z in v)
    return False

def literal(node):
    need(sum(1 for _ in ast.walk(node))<=512)
    v=ast.literal_eval(node)
    need(simple(v))
    return v

def header(code,name,cls):
    tree=ast.parse(code)
    if cls:
        cs=[a for a in tree.body if isinstance(a,ast.ClassDef) and a.name=='Solution']
        need(len(cs)==1)
        tree=cs[0]
    funcs=[v for v in tree.body if isinstance(v,ast.FunctionDef) and not v.name.startswith('_')
           and (not name or v.name==name)]
    need(len(funcs)==1)
    fn=funcs[0];a=fn.args
    need(not fn.decorator_list and not (a.kwonlyargs or a.kwarg or a.vararg or a.posonlyargs or a.defaults))
    params=[a.arg for a in a.args]
    if cls:
        need(params and params.pop(0)=='self')
    return fn.name,params

def assertion(text,code):
    need(type(text)==str and len(text)<=4096)
    stmts=ast.parse(text.strip()).body
    need(len(stmts)==1 and isinstance(stmts[0],ast.Assert) and stmts[0].msg is None)
    e=stmts[0].test
    need(isinstance(e,ast.Compare) and len(e.ops)==1 and isinstance(e.ops[0],ast.Eq))
    call=e.left
    need(isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and not call.keywords)
    name,args=header(code,call.func.id,False)
    need(len(args)==len(call.args))
    return ('function',[name,repr([literal(a) for a in call.args])],repr(literal(e.comparators[0])))

def solution(inp,out,code):
    need(len(inp)+len(out)<=4096 and '#' not in inp+out)
    name,args=header(code,None,True)
    call=ast.parse('example('+inp.strip()+')',mode='eval').body
    need(isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=='example' and not call.args)
    need([v.arg for v in call.keywords]==args and bool(args))
    val=[literal(z.value) for z in call.keywords]
    y=out.strip()
    if y in ('true','false'):y=y.title()
    return ('solution',[name,repr(val)],repr(literal(ast.parse(y,mode='eval').body)))

def stdin(x,y):
    for v in (x,y):
        need(type(v)==str and 0<len(v)<=4096 and v.strip() and v.isascii() and
             all(k.isprintable() or k in '\r\n\t' for k in v))
    return ('stdin',x,y)

def candidates(source,q,pub):
    if source=='mbpp':
        need(pub['is_assert'] is True and pub['output'] is None)
        return 'declared_assert',[(t,) for t in pub['input']]
    if source=='debug':
        need(pub['is_assert'] is False and type(pub['output'])==type(pub['input'])==list)
        return 'declared_io',list(zip(pub['input'],pub['output'],strict=True))
    if source=='codeforce':
        m=re.findall(r'(?im)^(demo|sample) input:\s*([^\n]+)\n\s*\1 output:\s*([^\n]+)',q)
        need(len(m)==1)
        _,left,right=m[0]
        need(max(len(left),len(right))<=20000)
        a,b=ast.literal_eval(left.strip()),ast.literal_eval(right.strip())
        need(type(a)==type(b)==list)
        return 'question_io',list(zip(a,b,strict=True))
    need(source=='live-code-bench')
    return 'question_args',re.findall(r'(?im)^Example [0-9]+:\s*Input:[ \t]*([^\n]+)\nOutput:[ \t]*([^\n]+)',q)

BAD=(Reject,ValueError,SyntaxError,RecursionError,TypeError,OverflowError)
def collect(source,q,pub,code):
    c=Counter()
    try:origin,rows=candidates(source,q,pub)
    except BAD:return [],dict(structure=1)
    if not rows:return [],dict(no_example=1)
    witnesses={};conflicts=set()
    for j,row in enumerate(rows):
        c['offered']+=1
        try:
            if origin=='declared_assert':m,x,y=assertion(*row,code)
            elif origin=='question_args':m,x,y=solution(*row,code)
            else:m,x,y=stdin(*row)
        except BAD:
            c['unparsed']+=1;continue
        k=digest([m,x])
        if k in witnesses:
            if witnesses[k]['y']!=y:conflicts.add(k)
            else:c['duplicate']+=1
        else:witnesses[k]=dict(mode=m,x=x,y=y,origin=origin,position=j)
    c['conflicts']=len(conflicts)
    if conflicts:return [],dict(c)
    if witnesses and safety(code,'stdin' if origin.endswith('_io') else 'assert'):
        c['filtered']=len(witnesses);return [],dict(c)
    return list(witnesses.values()),dict(c)

def test():
    a='def f(v): return v'
    b='class Solution:\n def first(self,v): return v'
    assert assertion('assert f([3]) == [3]',a)[2]=='[3]'
    assert solution('v = "x"','"x"',b)[1]==['first',"['x']"]
    for s in ('assert f(v) == 1','assert f(1) != 2','assert f(g(1)) == 2',
              'assert f(1) == 2; pass','assert wrong(1) == 1','assert f(1) == 1 == 2'):
        try:assertion(s,a)
        except BAD:pass
        else:raise AssertionError('unsafe assertion')
    pub=dict(is_assert=True,output=None,input=['assert f(0) == 0','assert f(0) == 1'])
    assert collect('mbpp','',pub,a)[1]['conflicts']==1
    assert not collect('mbpp','',dict(pub,input=[]),a)[0]
    assert not collect('live-code-bench','Example 1:\nInput: x = 2\nOutput: 3',{},b)[0]
    example="Demo Input:\n['1\\n']\n\nDemo Output:\n['7\\n']"
    assert collect('codeforce',example,{},'print(input())')[0][0]['y']=='7\n'
    assert not collect('codeforce',example,{},'pass')[0]
    return True

if __name__=='__main__':
    assert test()
    print('PASS synthetic public contract tests')
