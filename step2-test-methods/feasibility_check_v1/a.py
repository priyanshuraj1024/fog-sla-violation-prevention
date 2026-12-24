from sim import *;import pickle
from sklearn.metrics import roc_auc_score as A
K=traceK();MM={k:fit(k,K) for k in('syn','trace')};pickle.dump((K,MM),open('m.pkl','wb'))
X=np.random.rand(6,10);t0=time.time();[MM['syn'](X) for _ in range(500)];print('ms/decision fast path',(time.time()-t0)*2)
