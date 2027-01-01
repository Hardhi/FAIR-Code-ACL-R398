"""Region construction and obligation routing. Host launchers and local paths omitted."""
from __future__ import annotations
import ast, collections, hashlib, json, math, re
from typing import Any, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Tuple
MAX_REGIONS=16
PCR_TOP_K=3
WRSG_REVISION = "v148a-r1-answer-specific-structural-wrsg-v1"
ROUTER_REVISION = "v148a-r1-exact-v76-plus-frozen-obligation-routing-v1"
OBLIGATIONS = {
    "O_FUNC": {"dimension": "Correctness Verification", "query": "correctness computation condition comparison return loop call value semantics algorithm", "kinds": {"RETURN","CONDITION","LOOP","ASSIGNMENT","CALL","FUNCTION"}},
    "O_BOUNDARY": {"dimension": "Robustness Validation", "query": "robustness boundary empty null none exception guard index range input validation malformed edge case", "kinds": {"CONDITION","LOOP","EXCEPTION","ASSERT","INPUT","INDEX"}},
    "O_OUTPUT": {"dimension": "Output Format Compliance", "query": "output return print format order type serialization interface whitespace delimiter", "kinds": {"RETURN","OUTPUT","CALL","FORMAT"}},
}
def canonical(v: Any)->str: return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str)

def sha_text(v: Any)->str: return hashlib.sha256(str(v).encode("utf-8",errors="ignore")).hexdigest()

def object_hash(v: Any)->str: return sha_text(canonical(v))

def minmax(xs:Sequence[float])->List[float]:
    fs=[float(x) for x in xs if math.isfinite(float(x))]
    if not fs:return [0.0]*len(xs)
    lo,hi=min(fs),max(fs)
    if hi<=lo:return [1.0 if math.isfinite(float(x)) else 0.0 for x in xs]
    return [(float(x)-lo)/(hi-lo) if math.isfinite(float(x)) else 0.0 for x in xs]

def stable_score(*parts:Any)->float: return int(sha_text("::".join(map(str,parts)))[:16],16)/float(16**16)

def tokens(s:str)->List[str]:return [x.lower() for x in re.findall(r"[A-Za-z_]\w*|\d+",str(s))]

def overlap(a:str,b:str)->float:
    x,y=set(tokens(a)),set(tokens(b)); return len(x&y)/math.sqrt(len(x)*len(y)) if x and y else 0.0

def complexity(s:str)->float:return float(len(re.findall(r"[A-Za-z_]\w*|\d+|==|!=|<=|>=|[-+*/%<>{}()[\].,:;]",str(s))))

def kind(line:str,node_type:str="")->str:
    x=str(line).strip().lower()
    if node_type=="Return" or x.startswith("return"):return "RETURN"
    if node_type in {"If","Compare","Match"} or x.startswith(("if ","elif ","switch ")):return "CONDITION"
    if node_type in {"For","AsyncFor","While"} or x.startswith(("for ","while ")):return "LOOP"
    if node_type in {"Try","Raise"} or x.startswith(("try:","except ","catch ","throw ","raise ")):return "EXCEPTION"
    if node_type=="Assert" or x.startswith("assert "):return "ASSERT"
    if re.search(r"\b(input|readline|scanner|cin\s*>>)\b",x):return "INPUT"
    if re.search(r"\b(print|printf|cout\s*<<|console\.log)\b",x):return "OUTPUT"
    if node_type in {"Assign","AnnAssign","AugAssign"} or re.search(r"(?<![=!<>])=(?!=)",x):return "ASSIGNMENT"
    if node_type in {"FunctionDef","AsyncFunctionDef"}:return "FUNCTION"
    if node_type=="Call" or re.search(r"\b[A-Za-z_]\w*\s*\(",x):return "CALL"
    if "[" in x and "]" in x:return "INDEX"
    return "STATEMENT"

def fragment(lines:Sequence[str],a:int,b:int)->str:return "\n".join(lines[max(1,a)-1:min(len(lines),max(a,b))])

def structural_wrsg(code:str,source_id:str,language:str)->Dict[str,Any]:
    lines=code.splitlines(); nodes=[]; edges=[]; regions=[]
    def node(tp,name,a,b,frag,attrs=None):
        nid=f"N{len(nodes):05d}"; nodes.append({"node_id":nid,"node_type":tp,"name":name,"start_line":a,"end_line":b,"fragment":frag,"attributes":dict(attrs or {})}); return nid
    file_id=node("file","module",1,max(1,len(lines)),code,{"language":language}); owner=file_id; prev=None; vars={}
    ast_mode=False; tree=None
    if language=="python":
        try: tree=ast.parse(code); ast_mode=True
        except Exception: pass
    if ast_mode:
        parent={}
        for p in ast.walk(tree):
            for c in ast.iter_child_nodes(p):parent[c]=p
        scope_nodes={id(tree):file_id}
        for n in ast.walk(tree):
            if not hasattr(n,"lineno"):continue
            a=int(n.lineno); b=int(getattr(n,"end_lineno",a) or a); frag=fragment(lines,a,b); tp=type(n).__name__
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                nid=node("function",n.name,a,b,frag,{"async":isinstance(n,ast.AsyncFunctionDef)}); edges.append({"source":file_id,"relation":"contains","target":nid,"attributes":{}}); scope_nodes[id(n)]=nid
            elif isinstance(n,ast.ClassDef):
                nid=node("class",n.name,a,b,frag); edges.append({"source":file_id,"relation":"contains","target":nid,"attributes":{}}); scope_nodes[id(n)]=nid
            elif isinstance(n,ast.Name):
                name=n.id
                if name not in vars:vars[name]=node("variable",name,a,a,frag); edges.append({"source":file_id,"relation":"contains","target":vars[name],"attributes":{}})
                rel="writes" if isinstance(n.ctx,ast.Store) else "reads"; edges.append({"source":file_id,"relation":rel,"target":vars[name],"attributes":{"line":a}})
            if isinstance(n,(ast.If,ast.For,ast.AsyncFor,ast.While,ast.Try,ast.With,ast.AsyncWith,ast.Return,ast.Raise,ast.Assert,ast.Match,ast.Call,ast.Assign,ast.AnnAssign,ast.AugAssign)):
                k=kind(frag,tp); rid=f"R{len(regions):03d}"; regions.append({"region_id":rid,"start_line":a,"end_line":b,"line_n":b-a+1,"node_type":tp,"kind":k,"fragment":frag,"lexical_complexity":complexity(frag)})
                lid=node("logic_spec",k,a,b,frag,{"kind":k}); edges.append({"source":lid,"relation":"anchored_at","target":file_id,"attributes":{}})
                if prev is not None:edges.append({"source":prev,"relation":"flows_to","target":lid,"attributes":{}})
                prev=lid
                if isinstance(n,ast.Call):
                    nm=n.func.id if isinstance(n.func,ast.Name) else (n.func.attr if isinstance(n.func,ast.Attribute) else "<dynamic>"); cid=node("function",nm,a,b,frag,{"external_or_dynamic":True}); edges.append({"source":file_id,"relation":"calls","target":cid,"attributes":{"line":a}})
    else:
        for ln,line in enumerate(lines,1):
            if not line.strip():continue
            fm=re.search(r"(?:def|function|[\w<>\[\],?]+)\s+([A-Za-z_]\w*)\s*\(",line)
            if fm: owner=node("function",fm.group(1),ln,ln,line); edges.append({"source":file_id,"relation":"contains","target":owner,"attributes":{}})
            cm=re.search(r"\b(class|interface|struct)\s+([A-Za-z_]\w*)",line)
            if cm: owner=node("class",cm.group(2),ln,ln,line); edges.append({"source":file_id,"relation":"contains","target":owner,"attributes":{}})
            for name in re.findall(r"\b([A-Za-z_]\w*)\s*(?:=|\+=|-=|\*=|/=)",line):
                if name not in vars:vars[name]=node("variable",name,ln,ln,line); edges.append({"source":owner,"relation":"contains","target":vars[name],"attributes":{}})
                edges.append({"source":owner,"relation":"writes","target":vars[name],"attributes":{"line":ln}})
            k=kind(line)
            if k!="STATEMENT":
                rid=f"R{len(regions):03d}"; regions.append({"region_id":rid,"start_line":ln,"end_line":ln,"line_n":1,"node_type":"Line","kind":k,"fragment":line,"lexical_complexity":complexity(line)})
                lid=node("logic_spec",k,ln,ln,line,{"kind":k}); edges.append({"source":lid,"relation":"anchored_at","target":owner,"attributes":{}})
                if prev is not None:edges.append({"source":prev,"relation":"flows_to","target":lid,"attributes":{}})
                prev=lid
    if not regions:
        for ln,line in enumerate(lines[:MAX_REGIONS],1):
            if line.strip():regions.append({"region_id":f"R{len(regions):03d}","start_line":ln,"end_line":ln,"line_n":1,"node_type":"Line","kind":kind(line),"fragment":line,"lexical_complexity":complexity(line)})
    regions=regions[:MAX_REGIONS]; nc=collections.Counter(n["node_type"] for n in nodes); ec=collections.Counter(e["relation"] for e in edges)
    out={"version":"V148A_R1_STRUCTURAL_WRSG_ROW_V1","wrsg_revision":WRSG_REVISION,"source_id":source_id,"artifact_sha256":sha_text(code),"language":language,"parse_mode":"PYTHON_AST" if ast_mode else "GENERIC_STRUCTURAL","nodes":nodes,"edges":edges,"regions":regions,"node_counts":dict(nc),"edge_counts":dict(ec),"node_n":len(nodes),"edge_n":len(edges),"region_n":len(regions),"routing_only_not_program_evidence":True,"wrsg_score_is_verdict_authority":False,"targets_read":False}; out["graph_sha256"]=object_hash(out); return out

def obligation_routes(source_id:str,question:str,regions:Sequence[Mapping[str,Any]],exact:bool)->Dict[str,Any]:
    vn=minmax([float(r.get("v76_combined",float("-inf"))) for r in regions]); out={}
    for oid,cfg in OBLIGATIONS.items():
        ranked=[]
        for i,r0 in enumerate(regions):
            r=dict(r0); lex=overlap(question+" "+cfg["query"],r.get("fragment","")); prior=1.0 if r.get("kind") in cfg["kinds"] else .25; span=min(1.0,math.log1p(float(r.get("line_n",1)))/math.log1p(20))
            if exact:score=.55*vn[i]+.30*lex+.10*prior+.05*span; backend="EXACT_V76_PLUS_FROZEN_OBLIGATION_ROUTING"
            else:score=.60*lex+.25*prior+.10*span+.05*stable_score(source_id,oid,r.get("region_id"),ROUTER_REVISION); backend="TARGET_FREE_STRUCTURAL_FALLBACK"
            r.update({"obligation_id":oid,"dimension":cfg["dimension"],"route_score":float(score),"route_backend":backend,"route_score_is_program_evidence":False}); ranked.append(r)
        ranked.sort(key=lambda r:(-float(r["route_score"]),str(r["region_id"])))
        out[oid]={"obligation_id":oid,"dimension":cfg["dimension"],"route_backend":ranked[0]["route_backend"] if ranked else "NO_ROUTE","ranked_regions":ranked,"top_region_ids":[str(r["region_id"]) for r in ranked[:PCR_TOP_K]],"routing_only_not_program_evidence":True}
    return out
