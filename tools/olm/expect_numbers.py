import json,collections
import sys; S = sys.argv[1].rstrip('/') + '/'   # dossier de travail
pos=collections.defaultdict(collections.Counter)
for k,sh in (('A',22),('B',0),('C',0)):
  for r in json.load(open(S+f'olm{k}.json')): pos[r['n']][r['pageC']]+=1
# consensus monotone
res={};prev=0
allp=[(n,c.most_common()) for n,c in sorted(pos.items())]
conf={n:c.most_common(1)[0] for n,c in pos.items()}
for n,c in allp:
  best=c[0]
  near=[conf[m][0] for m in range(n-3,n+4) if m in conf and m!=n and conf[m][1]>=2]
  cand=[p for p,_ in c if not near or min(near)-1<=p<=max(near)+1]
  res[n]=cand[0] if cand else best[0]
E2=collections.defaultdict(list)
for n,p in res.items(): E2[p].append(n)
miss=[n for n in range(1,1027) if n not in res]
for n in miss:
  for p in {res.get(n-1),res.get(n+1)}-{None}: E2[p].append(n)
for p in E2: E2[p]=sorted(set(E2[p]))
print('manquants partout',miss,'non monotone',[n for n in sorted(res) if n-1 in res and res[n]<res[n-1]])
json.dump(E2,open(S+'expect.json','w'))
