"""Offline wiring test: scripted responses, not an inference result."""
import json
from pathlib import Path
from unittest.mock import patch
import clauses
import contract99
import flat107
import language
import parse377
import pipeline as pipe
import routing371 as routing
from faircode import r98

FIXTURE = Path(__file__).resolve().parents[2] / 'Data/examples/lucky.json'

class Characters:
    @staticmethod
    def encode(s, add_special_tokens=False):
        return list(map(ord, s))

def example():
    r = json.loads(FIXTURE.read_bytes())
    assert r['answer'] == 's = input().strip()\nprint(len(s))'
    assert r['problem'] == ('Read a lucky number with 1 to 9 digits, all 4 or 7. '
                            'Print its 1-based rank among all lucky numbers in increasing order.')
    prompt = 'Rate each of these ten criteria from 1 to 10.\n' + r98.dump(r)
    r.update(prompt=prompt, group='synthetic', tag=dict(index=0, prompt_sha256=r98.raw(prompt.encode())))
    pid, q, code = r['pid'], r['problem'], r['answer']
    regions = routing.structural_wrsg(code, pid, 'python')['regions']
    # Only for this fixture: illustrative features in place of a trained encoder.
    for i, reg in enumerate(regions):
        reg['v76_combined'] = i
    def boundary(flag):
        return routing.obligation_routes(pid, q, regions, flag)['O_BOUNDARY']['ranked_regions']
    spans = routing.route(dict(code=code, question=q, language='python', checks=r['checks'], pid=pid),
                          dict(full=boundary(True), lexical=boundary(False)))
    return r, dict(index=0, group=r['group'], prompt=r['tag']['prompt_sha256'],
                   checks=r98.dig(r['checks']), code=r98.raw(code.encode()), routes=spans)

def main():
    if not __debug__:
        raise RuntimeError('Run without -O')
    assert clauses.negatives() == dict(positive=5, negative=24)
    assert parse377.UPSTREAM == r98.UP and parse377.selftest() and flat107.test()
    routing.rank.test()
    assert r98.selftest() == 12
    r, z = example()
    tok = Characters()
    def ask(kind, q, limit, allowed):
        if kind == 'lead':
            return 'The code may report the length instead of the rank. Try the second number.', False
        if kind == 'numeric':
            assert r['checks'][0] in q and all(s not in q for s in r['checks'][1:])
            return 9 if '"counterexample":null' in q else 7  # Input fixtures, not measured scores
        assert kind == 'review'
        req = json.loads(q.split('\n')[-1])
        assert req['target'] == 1 and req['unverified_lead']
        answer = 'RAW 4' if not req['verified_history'] else 'RAW 7'
        tokens = tuple(tok.encode(answer)) + (128009,)
        for i, y in enumerate(tokens):
            assert y in allowed(tokens[:i])
        return answer, False
    def replay(packet):
        assert packet['input'] in ('4\n','7\n') and packet['code'] == r['answer']
        return [dict(status='RETURNED', actual='1\n', lines=[1,2], edges=[[1,2]]) for _ in range(2)]
    key = r98.dig(r['problem'])[:12]
    mapping = contract99.cx.STD_MAPPING
    assert key not in mapping
    mapping[key] = 'lucky'
    try:
        state = pipe.run_one(r, z, tok, ask, replay, language.Unique(tok))
    finally:
        del mapping[key]
    valid = state['history']
    assert [a['state'] for a in valid] == ['PASS','OUTPUT_MISMATCH']
    proof = state['proof']
    assert list(proof) == ['1'] and proof['1'][0]['controls'] == [valid[0]['event']['key']]
    card = proof['1'][0]['card']
    assert card['scope']=='rank_output' and card['expected']=='2' and card['observed'].strip()=='1'
    scores = pipe.score_items(r,proof,ask)
    assert list(scores)==['1'] and scores['1']['before']==9 and scores['1']['after']==7
    # Exercise the prompt budget, not real tokenizer lengths. A card must fit as a whole.
    def packed(t, text):
        return [int.from_bytes(text[i:i+4].encode(), 'big') for i in range(0,len(text),4)]
    with patch.object(pipe, 'ids', packed):
        tokens = packed(tok,r['prompt'])
        r['tag'].update(source='synthetic', input_tokens=len(tokens), encoded=r98.dig(tokens))
        prompt, shown = pipe.bridge(tok,r,proof)
        assert prompt.endswith(r['prompt']) and len(shown)==1 and pipe.text(card) in prompt
        oversized = dict(proof['1'][0],card=dict(card, observed='x'*1600))
        assert pipe.bridge(tok,r,{'1':[oversized]}) == (r['prompt'],[])
    assert pipe.sandbox.compare('7\n','2',[valid[0]['event'],{}])=='UNKNOWN'
    print('R398 scripted smoke passed: PASS + OUTPUT_MISMATCH, one control, only item 1 bound. No model or code execution.')

if __name__ == '__main__':
    main()
