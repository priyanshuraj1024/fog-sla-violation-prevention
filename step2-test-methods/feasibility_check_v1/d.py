# small training sets: is RF worse than formula?
from sim import *;import pickle
K,MM=pickle.load(open('m.pkl','rb'))
for kind in('syn','trace'):
  tr=[run(kind,'rand',s,[.3,.5,.7,.85][s%4],'none',K,None,n=1000)[1:3] for s in range(900,904)]
  X=np.vstack([a for a,_ in tr]);Y=np.concatenate([b for _,b in tr]);_,XT,YT,F,_=run(kind,'rand',7100,.6,'none',K,None,n=2000)
  for m in(100,300,1000,3000,10000):
    b=[]
    for r in range(5):
      i=np.random.default_rng(r).choice(len(Y),m,replace=False);rf=RandomForestClassifier(40,min_samples_leaf=5,random_state=r).fit(X[i],Y[i]);b.append(((rf.predict_proba(XT)[:,1]-YT)**2).mean())
    print(kind,m,'rf %.3f formula %.3f'%(np.mean(b),((F-YT)**2).mean()))
