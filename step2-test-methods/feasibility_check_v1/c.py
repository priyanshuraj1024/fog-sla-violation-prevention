from sim import *;import pickle
K,MM=pickle.load(open('m.pkl','rb'));kind,shs=sys.argv[1],sys.argv[2].split(',')
R=[run(kind,p,s,.7,sh,K,MM[kind],n=2000) for sh in shs for p in('rr','ll','cloud','form','rf','chk','full','oracle') for s in range(500,510)]
pd.DataFrame(R).to_pickle(f'R_{kind}_{shs[0]}.pkl')
