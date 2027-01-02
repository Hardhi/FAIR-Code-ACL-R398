"""Portable post-run evaluation for the complete R410-Exec x R98 CodeGen comparison."""
import argparse
import hashlib
import json
from contextlib import redirect_stdout
import sys
from collections import Counter
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

import numpy as np

import parse377
from advanced410 import ARM
from faircode import r98
from guard99 import strict

ARMS = ['AdvancedCritique', 'CodeJudge', 'CheckEval', 'MAD']
ALL = ARMS + [ARM]
PAIRS = [(ARM, a) for a in ARMS]
OUTCOMES = ['MSE', 'MAE', 'SER']
SPLITS = dict(evaluation=2511, development=547, fallback=142)


def holm(ps):
    out = [None] * len(ps)
    floor = 0.0
    for k, i in enumerate(sorted(range(len(ps)), key=lambda i: 1 if ps[i] is None else ps[i])):
        if ps[i] is None:
            continue
        floor = max(floor, min(1.0, (len(ps) - k) * ps[i]))
        out[i] = floor
    return out


# Same loss, cluster weighting, resampling streams and test families as the run.
def avg(m):
    if not len(m):return dict(n=0)
    return dict(n=len(m),MSE=float(m[:,0].mean()),MAE=float(m[:,1].mean()),SER=float(m[:,2].mean()),severe=int(m[:,2].sum()))

def tests(loss,groups,paired):
    ids,where=np.unique(groups,return_inverse=True)
    g=len(ids);weights=np.bincount(where)
    assert g==1976
    total=np.zeros((g,5,3));np.add.at(total,where,loss)
    deltas=np.stack([total[:,i,:]-total[:,j,:] for i,j in [(4,k) for k in range(4)]],axis=1)
    obs=deltas.sum(axis=0);bs=[];extreme=np.zeros_like(obs,dtype=np.int64)
    bootstrap,flip=[np.random.default_rng(k) for k in np.random.SeedSequence(42).spawn(2)]
    steps=10000
    for start in range(0,steps,128):
        shape=(min(128,steps-start),g)
        draw=bootstrap.integers(g,size=shape)
        bs.append(deltas[draw].sum(axis=1)/weights[draw].sum(axis=1)[:,None,None])
        s=2*flip.integers(2,size=shape)-1
        h=(s@deltas.reshape(g,-1)).reshape(-1,4,3)
        extreme+=(abs(h)>=abs(obs)-1e-10).sum(axis=0)
    lo,hi=np.quantile(np.concatenate(bs),[.025,.975],axis=0)
    p=(1+extreme)/(1+steps)
    holm=np.column_stack([paired.holm(p[:,0]),np.array(paired.holm(p[:,1:].ravel())).reshape(-1,2)])
    all12=np.array(paired.holm(p.ravel())).reshape(4,3)
    result=[]
    for j,(a,b) in enumerate(PAIRS):
        z=dict(first=a,second=b,n=len(groups),clusters=g)
        for i,k in enumerate(OUTCOMES):
            z[k]=dict(delta=float(obs[j,i]/len(groups)),ci95=[float(lo[j,i]),float(hi[j,i])],
                      p=float(p[j,i]),adjusted=float(holm[j,i]),holm12=float(all12[j,i]))
        result.append(z)
    return result


def records(path):
    with path.open('rb') as fp:
        for line in fp:
            yield strict(line)


def fingerprint(path):
    with path.open('rb') as fp:
        return hashlib.file_digest(fp, 'sha256').hexdigest()


def inputs(args):
    return {'rows': args.rows, ARM: args.predictions,
            **{a: args.baselines / (a + '.jsonl') for a in ARMS}}


def aligned(args):
    """Check the manifest and prediction sets before any rating is accessed."""
    files = inputs(args)
    tags, splits, groups, keys = [], [], [], set()
    for i, row in enumerate(records(args.rows)):
        tag = row['tag']
        assert row['index'] == tag['index'] == i
        assert tag['prompt_sha256'] == r98.raw(row['prompt'].encode())
        assert tag['prompt_sha256'] not in keys
        keys.add(tag['prompt_sha256'])
        tags.append(tag)
        groups.append(row['group'])
        splits.append(row['split'])
    assert len(tags) == 3200 and Counter(splits) == SPLITS and len(set(groups)) == 1976
    outputs = {}
    for name in ALL:
        texts = []
        for i, (tag, row) in enumerate(zip(tags, records(files[name]), strict=True)):
            assert row['method'] == name and all(row[k] == v for k,v in tag.items())
            assert isinstance(row['generated'], str) and type(row['eos']) is bool
            if name == ARM:
                assert row['split'] == splits[i]
                calls = row['calls']
                kinds = [c['kind'] for c in calls]
                if splits[i] == 'fallback':
                    assert kinds == ['advanced'] and not row['probes'] and row['path'] == 'fallback'
                else:
                    assert 3 <= len(calls) <= 7 and len(row['probes']) <= len(calls)-2
                    assert kinds == ['lead'] + ['review'] * (len(calls)-2) + ['advanced']
                req = calls[-1]['request']
                assert req['index'] == i and req['seed'] == 42+i and req['original'] == tag['prompt_sha256']
                assert req['method'] == ARM and req['scorer'] == r98.PH and req['parser'] == r98.UP
                assert calls[-1]['result']['generated'] == row['generated']
                assert row['eos'] == calls[-1]['result']['eos']
                assert row['generated_tokens'] == calls[-1]['result']['output_tokens']
            else:
                assert row['protocol'] == r98.PH
            texts.append(row['generated'])
        outputs[name] = texts
    return tags, np.array(splits), np.array(groups), outputs


def references(path, tags):
    lookup = {}
    for row in records(path):
        if row['source'] == 'stackoverflow':
            continue
        k = row['source'], row['prompt_sha256']
        assert k not in lookup and type(row['rating']) is int and 0 <= row['rating'] <= 10
        lookup[k] = row['rating']
    assert len(lookup) == len(tags)
    return [lookup[t['source'], t['prompt_sha256']] for t in tags]


def evaluator(path):
    # The upstream file is supplied locally, not bundled or downloaded.
    assert fingerprint(path) == r98.UP == parse377.UPSTREAM
    loader = SourceFileLoader('official_eval', str(path))
    mod = module_from_spec(spec_from_loader(loader.name, loader))
    loader.exec_module(mod)
    return mod.Eval_CodeCriticBench


def check_official(cls, tags, texts, y, values):
    ev = cls.__new__(cls)
    ev.output_key_name = 'generated'
    ev.advanced_data = [dict(generated=s, source=t['source'], rating=r)
                        for t, s, r in zip(tags, texts, y, strict=True)]
    calls = []
    def capture(gold, pred):
        if not gold:
            return None
        calls.append((gold, pred))
        return cls._cal_mse(gold, pred)
    ev._cal_mse = capture
    with redirect_stdout(sys.stderr):
        ev._eval_advanced_coarse()
    assert calls == [(y, values)] * 2
    assert ev.mse_gen_all == ev.mse_all == sum((a-b)**2 for a,b in zip(y, values)) / len(y)


def report(tags, splits, groups, outputs, ratings, official=None):
    scores, losses = {}, []
    for name in ALL:
        texts = outputs[name]
        vals = [parse377.coarse(s)[0] for s in texts]
        if official:
            check_official(official, tags, texts, ratings, vals)
        err = np.abs(np.array(vals) - np.array(ratings))
        loss = np.stack([err**2, err, err >= 4], axis=1)
        losses.append(loss)
        scores[name] = dict(full=avg(loss), by_split={k: avg(loss[splits == k]) for k in SPLITS})
    paired = tests(np.stack(losses, axis=1), groups, sys.modules[__name__])
    return dict(metrics=scores, paired=paired, official_verified=bool(official),
                primary='MSE, Holm over four comparisons; differences are FAIR-Code minus baseline.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=('seal', 'score'))
    for key in ('rows','predictions','baselines','receipt'):
        p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--references', type=Path)
    p.add_argument('--official', type=Path, help='Trusted local copy of the pinned upstream evaluator')
    args = p.parse_args()
    if not __debug__:
        p.error('Assertions must be enabled.')
    if args.mode == 'seal' and (args.references or args.official):
        p.error('Sealing takes no references or evaluator.')
    if args.mode == 'score' and not args.references:
        p.error('Scoring requires --references.')
    assert parse377.selftest() and parse377.UPSTREAM == r98.UP
    files = inputs(args)
    receipt = dict(files={k:fingerprint(v) for k,v in files.items()}, n=3200, scorer=r98.PH)
    if args.mode == 'score':
        assert strict(args.receipt.read_bytes()) == receipt
    tags, splits, groups, outputs = aligned(args)
    assert receipt['files'] == {k:fingerprint(v) for k,v in files.items()}
    if args.mode == 'seal':
        with args.receipt.open('x', encoding='utf-8') as fp:
            fp.write(r98.dump(receipt) + '\n')
        print('Prediction set sealed. No references read.')
        return
    ratings = references(args.references, tags)
    official = evaluator(args.official) if args.official else None
    print(r98.dump(report(tags, splits, groups, outputs, ratings, official)))


if __name__ == '__main__':
    main()
