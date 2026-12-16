"""A6 judge metrics for the paper (Section 5.1).

Reads the Block A logs under runs/ and writes results/blockA/a6_metrics.json.
Run from the jev-benchmark repo root with the project environment:
    uv run python paper/analysis/a6_analyze.py
"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import json, os, glob, collections
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, cohen_kappa_score
R=str(ROOT / 'runs')
def L(p): return [json.loads(l) for l in open(sorted(glob.glob(f'{R}/{p}'))[-1]+'/calls.jsonl')]
rng=np.random.default_rng(42)
def exp_level(p): return sum(int(k)*v for k,v in p.items())
OUT={}
def evaluate(task, items):
    # items: list of (gold_binary, gold_graded_or_None, sonnet_score, sonnet_bin, jev_score, jev_bin, sonnet_cost, jev_cost)
    res={}
    for who,si,bi,ci in (('sonnet',2,3,6),('jev',4,5,7)):
        s=np.array([x[si] for x in items]); b=np.array([x[bi] for x in items]); g=np.array([x[0] for x in items]); gg=np.array([x[1] if x[1] is not None else x[0] for x in items],float)
        auc=float(roc_auc_score(g,s)) if len(set(g))>1 else None
        sp=float(spearmanr(s,gg).correlation)
        kap=float(cohen_kappa_score(g,b))
        bs=[]
        for _ in range(1000):
            i=rng.integers(0,len(g),len(g))
            if len(set(g[i]))>1: bs.append(roc_auc_score(g[i],s[i]))
        res[who]=dict(n=len(items), auroc=auc, auroc_ci=[float(np.quantile(bs,.025)),float(np.quantile(bs,.975))], spearman=sp, kappa=kap,
                      cost_per_item=float(np.mean([x[ci] for x in items])), acc=float(np.mean(b==g)))
    return res
# relevance (A2 test)
son=L('a6_judge-relevance-anthropic-claude-sonnet-5.5-*'); a2={r['example_id']:r for r in L('a2_filter-test-*') if r['valid_output']}
it=[]
for r in son:
    if not r['valid_output'] or r['example_id'] not in a2: continue
    j=a2[r['example_id']]; sc=exp_level(r['probabilities'])
    it.append((bool(r['gold_label']), None, sc, sc>=2, float(j['meta']['positive_prob']), float(j['meta']['positive_prob'])>=0.5, r['meta'].get('m2_cost_usd',r['cost_usd']), j['cost_usd']))
OUT['relevance']=evaluate('relevance',it)
# graded (A1 trec-covid test, both retrievers)
son=L('a6_judge-graded-anthropic-claude-sonnet-5.5-*')
a1={}
for d in glob.glob(f'{R}/a1_rerank-trec-covid-*-test-*'):
    for l in open(d+'/calls.jsonl'):
        r=json.loads(l)
        if r['model_requested']=='typesafe/jev-1.14' and r['valid_output']: a1[r['example_id']]=r
it=[]
for r in son:
    if not r['valid_output'] or r['example_id'] not in a1: continue
    j=a1[r['example_id']]; sc=exp_level(r['probabilities']); g=int(r['gold_label'] or 0)
    it.append((g>0, g, sc, sc>=2, float(j['meta']['score']), int(j['decision'])>=2, r['meta'].get('m2_cost_usd',r['cost_usd']), j['cost_usd']))
OUT['graded']=evaluate('graded',it)
# faithfulness (A5 answer level)
son=L('a6_judge-faithfulness-anthropic-claude-sonnet-5.5-*')
byA=collections.defaultdict(list)
for r in L('a5_groundedness-test-*'):
    if r['valid_output']: byA[r['meta']['answer_id']].append(r)
it=[]
for r in son:
    if not r['valid_output'] or r['example_id'] not in byA: continue
    cl=byA[r['example_id']]; mn=min(float(x['meta']['positive_prob']) for x in cl); sc=exp_level(r['probabilities'])
    faithful=not r['meta']['hallucinated']
    it.append((faithful, None, sc, sc>=2, mn, mn>=0.5, r['meta'].get('m2_cost_usd',r['cost_usd']), sum(x['cost_usd'] for x in cl)))
OUT['faithfulness']=evaluate('faithfulness',it)
OUT['sonnet_runs']=[dict(run=os.path.basename(d), n=sum(1 for _ in open(d+'/calls.jsonl'))) for d in sorted(glob.glob(f'{R}/a6_judge-*sonnet-5.5*'))]
json.dump(OUT,open(str(ROOT / 'results' / 'blockA' / 'a6_metrics.json'),'w'),default=float)
for t in ('relevance','graded','faithfulness'):
    for w in ('sonnet','jev'): print(t,w,{k:(round(v,4) if isinstance(v,float) else v) for k,v in OUT[t][w].items()})
