from sim import *;import pickle
from sklearn.metrics import roc_auc_score as A
K,MM=pickle.load(open('m.pkl','rb'));kind=sys.argv[1]
for sh in('none','mix','slow','tight','noise','small','bias','resize','wan'):
  B=[]
  for sd in(7001,7002,7003):
    o,X,Y,F,L=run(kind,'rand',sd,.6,sh,K,MM[kind],n=2000);h=len(Y)//2
    node=np.tile(np.arange(6),len(Y)//6)
    B.append([Y[h:].mean(),((F-Y)[h:]**2).mean(),((L-Y)[h:]**2).mean()]+[((L-Y)[h:][node[h:]==q]**2).mean()-((F-Y)[h:][node[h:]==q]**2).mean() for q in range(6)])
  print(kind,sh,'base/form/rf + per-node (rf-form; >0 = rf worse)',np.round(np.mean(B,0),3).tolist(),flush=True)
