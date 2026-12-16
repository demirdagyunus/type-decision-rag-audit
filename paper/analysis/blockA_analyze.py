"""Block A metrics for the paper (Section 5.1, Figure 3, Table 5).

Reads the Block A logs under runs/ and writes results/blockA/blockA_metrics.json.
Run from the jev-benchmark repo root with the project environment:
    uv run python paper/analysis/blockA_analyze.py
"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import json, glob, os, math, collections
import numpy as np
from sklearn.metrics import roc_auc_score, brier_score_loss, cohen_kappa_score, precision_recall_fscore_support, f1_score, matthews_corrcoef, confusion_matrix
from scipy.stats import spearmanr, kendalltau, wilcoxon

R = str(ROOT / 'runs')
def load(d): return [json.loads(l) for l in open(f'{R}/{d}/calls.jsonl')]
def one(pat): return os.path.basename(sorted(glob.glob(f'{R}/{pat}'))[0])
rng = np.random.default_rng(42)
B = 1000
OUT = {}

def pct(a, q): return float(np.percentile(a, q)) if len(a) else None
def lat(rows):
    a = [r['latency_ms'] for r in rows if not r['cached'] and r['latency_ms'] > 0]
    return dict(n=len(a), p50=pct(a,50), p90=pct(a,90), p95=pct(a,95), p99=pct(a,99), mean=float(np.mean(a)) if a else None, max=float(max(a)) if a else None)

def calib(p, y, nb=15):
    p = np.asarray(p, float); y = np.asarray(y, bool)
    edges = np.linspace(0,1,nb+1); ece=0; bins=[]
    for i in range(nb):
        up = p < edges[i+1] if i < nb-1 else p <= edges[i+1]
        m = (p >= edges[i]) & up; c = int(m.sum())
        if not c: continue
        mc=float(p[m].mean()); acc=float(y[m].mean()); ece += c/len(p)*abs(acc-mc)
        bins.append([round(edges[i],3), round(edges[i+1],3), c, mc, acc])
    auc = float(roc_auc_score(y,p)) if y.any() and (~y).any() else None
    mce = max(abs(b[4]-b[3]) for b in bins) if bins else None
    return dict(ece=float(ece), mce=mce, brier=float(brier_score_loss(y,p)), auroc=auc, bins=bins, n=len(p), pos_rate=float(y.mean()))

def binm(y, yhat):
    y=np.asarray(y,bool); yhat=np.asarray(yhat,bool)
    tp=int((y&yhat).sum()); fp=int((~y&yhat).sum()); fn=int((y&~yhat).sum()); tn=int((~y&~yhat).sum())
    prec = tp/(tp+fp) if tp+fp else 0.0; rec = tp/(tp+fn) if tp+fn else 0.0
    f1 = 2*prec*rec/(prec+rec) if prec+rec else 0.0
    fpr = fp/(fp+tn) if fp+tn else 0.0
    bal = ((tp/(tp+fn) if tp+fn else 0)+(tn/(tn+fp) if tn+fp else 0))/2
    mcc = float(matthews_corrcoef(y,yhat)) if len(set(y))>1 and len(set(yhat))>1 else 0.0
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=prec,recall=rec,f1=f1,fpr=fpr,accuracy=(tp+tn)/len(y),balanced_acc=bal,mcc=mcc)

def boot(fn, n_items, clusters=None):
    vals=[]
    if clusters is not None:
        groups = collections.defaultdict(list)
        for i,c in enumerate(clusters): groups[c].append(i)
        keys=list(groups)
    for _ in range(B):
        if clusters is None: idx = rng.integers(0,n_items,n_items)
        else:
            ks = rng.integers(0,len(keys),len(keys)); idx = np.concatenate([groups[keys[k]] for k in ks])
        try:
            v=fn(idx)
            if v is not None and not math.isnan(v): vals.append(v)
        except Exception: pass
    return [float(np.quantile(vals,0.025)), float(np.quantile(vals,0.975))] if vals else [None,None]

def cov_risk(conf, correct, thr):
    conf=np.asarray(conf); ok=np.asarray(correct,bool); pts=[]
    for t in thr:
        e = conf>=t; c=int(e.sum())
        pts.append([float(t), c/len(conf), float((~ok[e]).mean()) if c else 0.0, c])
    return pts
def aurc(pts):
    o=sorted(pts,key=lambda p:p[1]); return float(sum((b[1]-a[1])*(a[2]+b[2])/2 for a,b in zip(o,o[1:])))
def cov_at(pts, r):
    e=[p[1] for p in pts if p[2]<=r and p[3]>0]; return max(e) if e else None

def runinfo(d, rows):
    jr=[r for r in rows if r['model_requested']!='first-stage']
    return dict(run=d, rows=len(rows), decisions=len(jr), valid=sum(r['valid_output'] for r in jr),
        errors=sum(1 for r in jr if r['error_type']), cached=sum(r['cached'] for r in jr), retries=sum(r['retries'] for r in jr),
        http=dict(collections.Counter(str(r['http_status']) for r in jr)), models=sorted({r['model_requested'] for r in jr}),
        returned=sorted({r['model_returned'] for r in jr if r['model_returned']}),
        cost=sum(r['cost_usd'] for r in jr), in_tok=sum(r['input_tokens'] for r in jr), out_tok=sum(r['output_tokens'] for r in jr),
        lat=lat(jr))

# Block A runs only: the role runs of 19 October 2026 (later Sonnet 5.5 judge runs are analysed by a6_analyze.py).
BLOCK_A = [d for d in sorted(os.listdir(R)) if d[:3] in ('a1_','a2_','a3_','a4_','a5_','a6_') and '-20261019-' in d]
OUT['runs']=[runinfo(d, load(d)) for d in BLOCK_A]

def dcg(g): return sum(gi/np.log2(i+2) for i,gi in enumerate(g))
def qmetrics(ranked, qrel):
    g=[qrel.get(d,0) for d in ranked]; ideal=sorted(qrel.values(), reverse=True); out={}
    for k in (1,3,5,10,20):
        idcg=dcg(ideal[:k]); out[f'ndcg@{k}']=dcg(g[:k])/idcg if idcg else 0.0
    rr=0.0
    for i,x in enumerate(g[:10]):
        if x>0: rr=1/(i+1); break
    out['mrr@10']=rr
    nrel=len(qrel)
    for k in (5,10,20): out[f'recall@{k}']=sum(1 for x in g[:k] if x>0)/nrel
    for k in (5,10): out[f'p@{k}']=sum(1 for x in g[:k] if x>0)/k
    hits=0; s=0
    for i,x in enumerate(g[:10]):
        if x>0: hits+=1; s+=hits/(i+1)
    out['map@10']=s/min(nrel,10)
    return out

A1=[]; A1_bins=[]
for d in sorted(os.listdir(R)):
    if not d.startswith('a1_'): continue
    rows=load(d)
    ds=rows[0]['dataset']; retr=rows[0]['meta']['retriever']; split='dev' if '-dev-' in d else 'test'
    by=collections.defaultdict(lambda: collections.defaultdict(dict)); grade={}
    for r in rows:
        if not r['valid_output']: continue
        q=r['meta']['query_id']; doc=r['meta']['doc_id']
        by[r['model_requested']][q][doc]=float(r['meta']['score'] or 0); grade[(q,doc)]=int(r['gold_label'] or 0)
    J='typesafe/jev-1.14'; queries=sorted(by[J])
    qrels={q:{doc:grade[(q,doc)] for doc in by[J][q] if grade[(q,doc)]>0} for q in queries}
    evalq=[q for q in queries if qrels[q]]
    per={}
    for sysn,label in (('first-stage','retrieval'),(J,'jev')):
        per[label]={}
        for q in evalq:
            sc=by[sysn][q]; per[label][q]=qmetrics(sorted(sc, key=lambda x:(-sc[x], x)), qrels[q])
    jr=[r for r in rows if r['model_requested']==J]
    rec=dict(dataset=ds, retriever=retr, split=split, run=d, queries=len(queries), eval_queries=len(evalq),
             candidates_per_q=len(jr)//max(1,len(queries)), rel_pairs=sum(len(v) for v in qrels.values()))
    for label in per:
        for m in per['jev'][evalq[0]]: rec[f'{label}_{m}']=float(np.mean([per[label][q][m] for q in evalq]))
    a=np.array([per['jev'][q]['ndcg@10'] for q in evalq]); b=np.array([per['retrieval'][q]['ndcg@10'] for q in evalq]); diffs=a-b
    rec['delta_ndcg@10']=float(diffs.mean()); rec['delta_rel_%']=float((a.mean()/b.mean()-1)*100) if b.mean() else None
    rec['jev_ndcg@10_ci']=boot(lambda i: float(a[i].mean()), len(a))
    rec['retrieval_ndcg@10_ci']=boot(lambda i: float(b[i].mean()), len(b))
    rec['delta_ci']=boot(lambda i: float(diffs[i].mean()), len(a))
    bd=np.array([diffs[rng.integers(0,len(a),len(a))].mean() for _ in range(B)])
    rec['p_boot_one_sided']=float(np.mean(bd<=0))
    try: rec['wilcoxon_p']=float(wilcoxon(a,b).pvalue) if np.any(diffs!=0) else 1.0
    except Exception: rec['wilcoxon_p']=None
    rec['wins']=int((diffs>1e-9).sum()); rec['ties']=int((np.abs(diffs)<=1e-9).sum()); rec['losses']=int((diffs<-1e-9).sum())
    s=[float(r['meta']['score'] or 0) for r in jr]; g=[int(r['gold_label'] or 0) for r in jr]
    rec['pair_auroc_rel']=float(roc_auc_score([x>0 for x in g], s))
    rec['pair_spearman_grade']=float(spearmanr(s,g).correlation)
    p=[(r['probabilities'].get('2',0)+r['probabilities'].get('3',0)) for r in jr]
    c=calib(p,[x>0 for x in g]); rec['p_rel_ece']=c['ece']; rec['p_rel_brier']=c['brier']
    lv=collections.Counter(r['decision'] for r in jr)
    for k in '0123': rec[f'level_{k}_share']=lv.get(k,0)/len(jr)
    rec['lat']=lat(jr); rec['cost_total']=sum(r['cost_usd'] for r in jr); rec['cost_per_query']=rec['cost_total']/len(queries)
    rec['in_tok_per_decision']=float(np.mean([r['input_tokens'] for r in jr])); rec['cached_share']=sum(r['cached'] for r in jr)/len(jr)
    A1.append(rec)
    if split=='test': A1_bins.append(dict(dataset=ds,retriever=retr,bins=c['bins']))
OUT['A1']=A1; OUT['A1_bins']=A1_bins

A2={}
for split in ('dev','test'):
    rows=[r for r in load(one(f'a2_filter-{split}-*')) if r['valid_output']]
    y=[bool(r['gold_label']) for r in rows]; p=[float(r['meta']['positive_prob']) for r in rows]
    q=[r['meta']['query_id'] for r in rows]; qt=[r['meta'].get('question_type') for r in rows]; tok=[int(r['meta'].get('tokens',0)) for r in rows]
    cal=calib(p,y); res=dict(n=len(rows), queries=len(set(q)), calib={k:v for k,v in cal.items() if k!='bins'}, bins=cal['bins'], sweep=[])
    byq=collections.defaultdict(list)
    for yi,pi,qi,ti in zip(y,p,q,tok): byq[qi].append((yi,pi,ti))
    for t in [0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9]:
        m=binm(y,[x>=t for x in p])
        m.update(threshold=t,
            gold_fully_kept=float(np.mean([all(pi>=t for yi,pi,ti in v if yi) for v in byq.values()])),
            any_gold_kept=float(np.mean([any(pi>=t for yi,pi,ti in v if yi) for v in byq.values()])),
            token_reduction=float(sum(ti for pi,ti in zip(p,tok) if pi<t)/sum(tok)),
            passages_kept_per_q=float(np.mean([sum(pi>=t for yi,pi,ti in v) for v in byq.values()])),
            empty_context_rate=float(np.mean([sum(pi>=t for yi,pi,ti in v)==0 for v in byq.values()])))
        res['sweep'].append(m)
    Y=np.array(y); P=np.array(p)
    res['auroc_ci']=boot(lambda i: float(roc_auc_score(Y[i],P[i])), len(Y), clusters=q)
    res['f1_05_ci']=boot(lambda i: binm(Y[i],P[i]>=0.5)['f1'], len(Y), clusters=q)
    res['ece_ci']=boot(lambda i: calib(P[i],Y[i])['ece'], len(Y), clusters=q)
    res['by_qtype']=[]
    for t_ in sorted(set(qt), key=str):
        ii=[i for i,x in enumerate(qt) if x==t_]; m=binm(Y[ii],P[ii]>=0.5); c=calib(P[ii],Y[ii])
        m.update(question_type=t_, n=len(ii), queries=len({q[i] for i in ii}), auroc=c['auroc'], ece=c['ece'], brier=c['brier']); res['by_qtype'].append(m)
    res['kappa_05']=float(cohen_kappa_score(Y, P>=0.5)); res['lat']=lat(rows); res['cost']=sum(r['cost_usd'] for r in rows)
    res['in_tok_mean']=float(np.mean([r['input_tokens'] for r in rows])); A2[split]=res
OUT['A2']=A2

A3a={}
for split in ('dev','test'):
    rows=[r for r in load(one(f'a3_routing-a3a-{split}-*')) if r['valid_output']]
    Y=np.array([bool(r['gold_label']) for r in rows]); P=np.array([float(r['meta']['positive_prob']) for r in rows]); cal=calib(P,Y)
    res=dict(n=len(rows), base_rate=float(Y.mean()), majority_acc=float(max(Y.mean(),1-Y.mean())), calib={k:v for k,v in cal.items() if k!='bins'}, bins=cal['bins'], sweep=[])
    for t in [0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9]:
        m=binm(Y,P>=t); m['threshold']=t; m['predicted_pos_rate']=float((P>=t).mean()); res['sweep'].append(m)
    res['auroc_ci']=boot(lambda i: float(roc_auc_score(Y[i],P[i])), len(Y)); res['kappa_05']=float(cohen_kappa_score(Y,P>=0.5))
    res['lat']=lat(rows); res['cost']=sum(r['cost_usd'] for r in rows); res['prob_hist']=[int(x) for x in np.histogram(P,bins=10,range=(0,1))[0]]
    A3a[split]=res
OUT['A3a']=A3a

A3b={}
for split,pat in (('dev','a3_routing-a3b-dev-*'),('test','a3_routing-a3b-test-20261019-185213')):
    rows=[r for r in load(one(pat)) if r['valid_output']]
    byb=collections.defaultdict(dict)
    for r in rows: byb[r['meta']['base_id']][r['meta']['order']]=r
    res=dict(n_rows=len(rows), n_base=len(byb)); labels=['simple','multi_hop']
    for o in (0,1):
        ref=[v[o] for v in byb.values() if o in v]; g=[r['gold_label'] for r in ref]; pr=[r['decision'] for r in ref]
        res[f'order{o}_acc']=float(np.mean([a==b for a,b in zip(g,pr)])); res[f'order{o}_macro_f1']=float(f1_score(g,pr,labels=labels,average='macro',zero_division=0))
    ref=[v[0] for v in byb.values()]; g=[r['gold_label'] for r in ref]; pr=[r['decision'] for r in ref]
    res['confusion']=confusion_matrix(g,pr,labels=labels).tolist()
    P_,R_,F_,S_=precision_recall_fscore_support(g,pr,labels=labels,zero_division=0)
    res['per_class']=[dict(label=l,precision=float(a),recall=float(b),f1=float(c),support=int(s)) for l,a,b,c,s in zip(labels,P_,R_,F_,S_)]
    res['all_rows_acc']=float(np.mean([r['gold_label']==r['decision'] for r in rows])); res['mcc']=float(matthews_corrcoef(g,pr))
    pairs=[v for v in byb.values() if len(v)>1]
    res['flip_rate']=float(np.mean([v[0]['decision']!=v[1]['decision'] for v in pairs]))
    sh=[abs(v[0]['probabilities']['multi_hop']-v[1]['probabilities']['multi_hop']) for v in pairs]
    res['mean_abs_prob_shift']=float(np.mean(sh)); res['max_abs_prob_shift']=float(np.max(sh))
    pm=np.array([r['probabilities']['multi_hop'] for r in ref]); ym=np.array([r['gold_label']=='multi_hop' for r in ref])
    cal=calib(pm,ym); res['calib']={k:v for k,v in cal.items() if k!='bins'}; res['bins']=cal['bins']
    corr=np.array([a==b for a,b in zip(g,pr)]); res['acc_ci']=boot(lambda i: float(corr[i].mean()), len(corr))
    res['lat']=lat(rows); res['cost']=sum(r['cost_usd'] for r in rows); A3b[split]=res
r1={r['example_id']:r for r in load('a3_routing-a3b-test-20261019-185213')}; r2={r['example_id']:r for r in load('a3_routing-a3b-test-20261019-185256')}
A3b['dup_identical_decisions']=float(np.mean([r1[k]['decision']==r2[k]['decision'] for k in r1])); A3b['dup_second_all_cached']=all(r['cached'] for r in r2.values())
OUT['A3b']=A3b

A4={}
for split in ('dev','test'):
    rows=[r for r in load(one(f'a4_abstention-{split}-*')) if r['valid_output']]
    for ds in sorted({r['request_params']['dataset'] for r in rows}):
        rr=[r for r in rows if r['request_params']['dataset']==ds]
        P=np.array([float(r['meta']['positive_prob']) for r in rr]); A=np.array([bool(r['gold_label']) for r in rr])
        cal=calib(P,A); conf=np.maximum(P,1-P); corr=(P>=0.5)==A
        pts=cov_risk(conf,corr,[0.5,0.55,0.6,0.65,0.7,0.75,0.8,0.85,0.9,0.95,0.97,0.99]); fine=cov_risk(conf,corr,list(np.linspace(0.5,1.0,51)))
        res=dict(n=len(rr), answerable_rate=float(A.mean()), accuracy=float(corr.mean()), unans_detection=binm(~A, P<0.5),
                 calib={k:v for k,v in cal.items() if k!='bins'}, bins=cal['bins'], coverage_risk=pts,
                 aurc=aurc(fine), cov_at_1=cov_at(fine,0.01), cov_at_5=cov_at(fine,0.05), cov_at_10=cov_at(fine,0.10))
        res['auroc_ci']=boot(lambda i: float(roc_auc_score(A[i],P[i])), len(A)); res['acc_ci']=boot(lambda i: float(corr[i].mean()), len(A))
        sw=[]
        for t in [0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9]:
            m=binm(A,P>=t); m['threshold']=t; m['abstain_rate']=float((P<t).mean()); sw.append(m)
        res['sweep']=sw; res['lat']=lat(rr); res['cost']=sum(r['cost_usd'] for r in rr); res['in_tok_mean']=float(np.mean([r['input_tokens'] for r in rr]))
        res['by_stratum']={s:dict(n=sum(1 for r in rr if r['stratum']==s), acc=float(np.mean([((float(r['meta']['positive_prob'])>=0.5)==bool(r['gold_label'])) for r in rr if r['stratum']==s])), mean_p_answerable=float(np.mean([float(r['meta']['positive_prob']) for r in rr if r['stratum']==s]))) for s in sorted({r['stratum'] for r in rr})}
        A4[f'{split}:{ds}']=res
OUT['A4']=A4

A5={}
for split in ('dev','test'):
    rows=[r for r in load(one(f'a5_groundedness-{split}-*')) if r['valid_output']]
    S=np.array([bool(r['gold_label']) for r in rows]); P=np.array([float(r['meta']['positive_prob']) for r in rows])
    ans=[r['meta']['answer_id'] for r in rows]; tt=[r['meta']['task_type'] for r in rows]; cal=calib(P,S)
    byA=collections.defaultdict(list)
    for r in rows: byA[r['meta']['answer_id']].append(r)
    res=dict(n_claims=len(rows), n_answers=len(byA), unsupported_claim_rate=float((~S).mean()), claims_per_answer_mean=len(rows)/len(byA),
             hallucinated_answer_rate=float(np.mean([v[0]['meta']['hallucinated_answer'] for v in byA.values()])),
             calib={k:v for k,v in cal.items() if k!='bins'}, bins=cal['bins'], claim_sweep=[], answer_sweep=[])
    G=[v[0]['meta']['hallucinated_answer'] for v in byA.values()]
    for t in [0.3,0.5,0.6,0.7,0.8,0.9,0.95]:
        m=binm(~S, P<t); m['threshold']=t; res['claim_sweep'].append(m)
        m=binm(G,[any(float(x['meta']['positive_prob'])<t for x in v) for v in byA.values()]); m['threshold']=t
        m['k3_pass']=bool(m['recall']>=0.8 and m['fpr']<=0.10); res['answer_sweep'].append(m)
    g=np.array(G); mn=np.array([min(float(x['meta']['positive_prob']) for x in v) for v in byA.values()])
    res['answer_auroc_minprob']=float(roc_auc_score(g,1-mn)); res['claim_auroc_unsupported']=float(roc_auc_score(~S,1-P))
    res['claim_auroc_ci']=boot(lambda i: float(roc_auc_score(~S[i],1-P[i])), len(S), clusters=ans)
    res['answer_auroc_ci']=boot(lambda i: float(roc_auc_score(g[i],1-mn[i])), len(g))
    res['answer_kappa_05']=float(cohen_kappa_score(g, mn<0.5)); res['by_task']=[]
    for t_ in sorted(set(tt)):
        ii=[i for i,x in enumerate(tt) if x==t_]; m=binm(~S[ii], P[ii]<0.5)
        m.update(task_type=t_, n_claims=len(ii), unsupported_rate=float((~S[ii]).mean()))
        try: m['auroc']=float(roc_auc_score(~S[ii],1-P[ii]))
        except Exception: m['auroc']=None
        m['ece']=calib(P[ii],S[ii])['ece']
        av=[v for v in byA.values() if v[0]['meta']['task_type']==t_]
        ma=binm([v[0]['meta']['hallucinated_answer'] for v in av],[any(float(x['meta']['positive_prob'])<0.5 for x in v) for v in av])
        m.update(ans_n=len(av), ans_precision=ma['precision'], ans_recall=ma['recall'], ans_f1=ma['f1'], ans_fpr=ma['fpr']); res['by_task'].append(m)
    req=[r for r in rows if r['cost_usd']>0]
    res['lat_per_request']=lat(req); res['cost']=sum(r['cost_usd'] for r in rows); res['cost_per_claim']=res['cost']/len(rows); res['cost_per_answer']=res['cost']/len(byA)
    res['in_tok_per_request']=float(np.mean([r['input_tokens'] for r in req]))
    lr=[(r['input_tokens'], r['latency_ms']) for r in req if not r['cached'] and r['latency_ms']>0]
    res['lat_vs_tokens_spearman']=float(spearmanr([a for a,b in lr],[b for a,b in lr]).correlation) if len(lr)>2 else None
    A5[split]=res
OUT['A5']=A5

A6={}
rows=[r for r in load(one('a2_filter-test-*')) if r['valid_output']]
A6['relevance_kappa']=float(cohen_kappa_score([bool(r['gold_label']) for r in rows],[float(r['meta']['positive_prob'])>=0.5 for r in rows])); A6['relevance_n']=len(rows)
gr=[]
for d in sorted(os.listdir(R)):
    if d.startswith('a1_') and '-test-' in d:
        jr=[r for r in load(d) if r['model_requested']!='first-stage']
        s=[float(r['meta']['score'] or 0) for r in jr]; g=[int(r['gold_label'] or 0) for r in jr]
        lvl={'0':0,'1':0,'2':1,'3':2}; pred=[lvl[r['decision']] for r in jr]
        gr.append(dict(dataset=jr[0]['dataset'], retriever=jr[0]['meta']['retriever'], n=len(jr), graded=max(g)>1,
            spearman=float(spearmanr(s,g).correlation), kendall=float(kendalltau(s,g).correlation),
            weighted_kappa=float(cohen_kappa_score(g,pred,weights='quadratic')), grade_dist={str(k):v for k,v in collections.Counter(g).items()}))
A6['graded']=gr; A6['faithfulness_answer_kappa']=A5['test']['answer_kappa_05']
OUT['A6']=A6
json.dump(OUT, open(str(ROOT / 'results' / 'blockA' / 'blockA_metrics.json'),'w'), default=float)
print('done', os.path.getsize(str(ROOT / 'results' / 'blockA' / 'blockA_metrics.json')))
