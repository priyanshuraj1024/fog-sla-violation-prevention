from sim import *;import pickle
K,MM=pickle.load(open('m.pkl','rb'));kind,sh=sys.argv[1:3]
R=[]
for lab,kw in(('eps0 W50',dict(eps=0)),('eps0 W100 mg.01',dict(eps=0,W=100,mg=.01)),('eps5 W50',dict(eps=.05))):
  for s in range(500,510):
    r=run(kind,'chk',s,.7,sh,K,MM[kind],n=2000,**kw);r['pol']=lab;R.append(r)
B=pd.read_pickle('R.pkl');b=B[(B.kind==kind)&(B['shift']==sh)&(B.pol=='rf')].set_index('seed').m2
R=pd.DataFrame(R)
for l,g in R.groupby('pol'):
  d=(g.set_index('seed').m2-b)*100;print(kind,sh,l,'minus rf pp %.2f sd %.2f switched %.1f%%'%(d.mean(),d.std(),g.sw2.mean()*100))
