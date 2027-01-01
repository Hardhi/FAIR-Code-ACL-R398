"""R398 extraction from the original run script."""
import re
import parse377

def diagnostic(s):
    # Strict extraction is reported separately, never used to repair the official parser.
    overall=re.findall(r'(?im)^\s*Comprehensive (?:evaluation:.*?[,.;]\s*)?(?:Comprehensive )?Score:\s*(10|[1-9])\s*[. ]*$',s)
    vals={}
    for i,v in re.findall(r'(?im)^\s*(10|[1-9])\.\s*[^\n]*?Score:\s*(10|[1-9])\s*[. ]*$',s):
        vals[i]=int(v) if i not in vals else None
    try:num,mode=parse377.coarse(s)
    except (ValueError,OverflowError):num,mode=None,'unparseable'
    return dict(official=num,source=mode,strict=int(overall[0]) if len(overall)==1 else None,items=vals)
