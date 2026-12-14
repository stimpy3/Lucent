"""The locked-test table for quarters 2-4 (practice calls). Run from backend/: python -I scripts/quarters_table.py"""
import json,glob,csv,collections,random,numpy as np
lang={(x['dataset'],x['speaker']):x['language'] for x in csv.DictReader(open('../data/test_parts.csv',encoding='utf-8'))}
R={k:json.load(open(glob.glob(f'results/live_calls_test_part{k}_e2v-gru_tags_cry_nofilter_s0.json')[0]))['calls_detail'] for k in (2,3,4)}
r=[x for v in R.values() for x in v]
assert not any(x['speaker'][0]=='bhavvani' for x in r)
def s(rows):
    fa=sum(x['false'] for x in rows); aud=[x for x in rows if x['audible'] and not x['false']]
    return fa,len(rows),sum(x['handoff_s'] is not None for x in aud),len(aud)
def ci(rows,B=4000):
    by=collections.defaultdict(list)
    for x in rows: by[tuple(x['speaker'])].append(x)
    keys=list(by); rng=random.Random(0); f=[]; c=[]
    for _ in range(B):
        smp=[x for k in rng.choices(keys,k=len(keys)) for x in by[k]]
        a,n,b,m=s(smp); f.append(a/n); c.append(b/max(m,1))
    return [f"{100*np.percentile(v,q):.0f}" for v in (f,c) for q in (2.5,97.5)]
def line(name,rows,rng=False):
    a,n,b,m=s(rows); p=len({tuple(x['speaker']) for x in rows})
    t=f"{name:10} people {p:2} | wrong {a}/{n} = {100*a/n:.1f}% | caught {b}/{m} = {100*b/max(m,1):.1f}%"
    if rng: l=ci(rows); t+=f" | range wrong {l[0]}-{l[1]}%, caught {l[2]}-{l[3]}%"
    print(t)
seen=[x for x in r if lang[tuple(x['speaker'])]!='Tamil']
line('SEEN',seen,True); line('TAMIL',[x for x in r if lang[tuple(x['speaker'])]=='Tamil'],True); line('ALL',r,True)
for l in sorted({lang[tuple(x['speaker'])] for x in r}): line(l,[x for x in r if lang[tuple(x['speaker'])]==l])
for k,v in R.items(): line(f'Q{k} seen',[x for x in v if lang[tuple(x['speaker'])]!='Tamil'])
for k in sorted({tuple(x['speaker']) for x in seen}): line(f'{k[0]}:{k[1]}',[x for x in seen if tuple(x['speaker'])==k])
print(collections.Counter(x['reason'] for x in r if x['false']))
