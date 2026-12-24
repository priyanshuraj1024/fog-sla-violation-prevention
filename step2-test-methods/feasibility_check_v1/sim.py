import numpy as np,pandas as pd,sys,json,time
from collections import deque
from scipy.stats import norm
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
SP=np.array([.5,.75,1,1.25,1.5,2.5]);LINK=.002;RTT=.06;SP0=SP.copy();BW=50e6/8
def workload(kind,n,rho,rng,shift,K):
    # returns est work, class cv, true work, deadline, size, arrivals
    if kind=='syn':
        def draw(n,pf):
            firm=rng.random(n)<pf
            mi=np.where(firm,rng.uniform(1028,4280,n),rng.uniform(100,372,n))/4000
            D=np.where(firm,rng.uniform(.5,2.5,n),rng.uniform(.1,.5,n))
            s=np.sqrt(np.log(1.25));return mi,np.full(n,.5),mi*rng.lognormal(-s*s/2,s,n),D
        pf=(.5,.8 if shift=='mix' else .5)
    else:
        A,B=K  # A: days<7 stats/samples ; B: later days
        def draw(n,late):
            src=B if late else A
            f=rng.choice(src['f'],n,p=src['p']);w=np.array([src['s'][x][rng.integers(len(src['s'][x]))] for x in f])
            m=np.array([A['m'][x] for x in f]);cv=np.array([A['cv'][x] for x in f])
            return m,cv,np.maximum(w,.001),m*rng.uniform(1.5,5,n)+.1
        pf=(0,1 if shift=='mix' else 0)
    a=draw(n//2,pf[0]);b=draw(n-n//2,pf[1]);e,cv,w,D=[np.r_[x,y] for x,y in zip(a,b)]
    lam=rho*SP[:5].sum()/a[2].mean() if kind=='syn' else rho*SP[:5].sum()/np.mean([A['m'][x] for x in rng.choice(A['f'],20000,p=A['p'])])
    t=np.cumsum(rng.exponential(1/lam,n));size=rng.uniform(.02,.3,n)*1e6
    h=n//2
    if shift=='tight':D[h:]=np.maximum(D[h:]*.4,.05)
    if shift=='noise':w[h:]=e[h:]*rng.lognormal(-.5*np.log(5),np.sqrt(np.log(5)),n-h)
    if shift=='small':e[h:]*=.2;w[h:]*=.2;D[h:]=.03+(D[h:]-.03)*.2
    if shift=='bias':w[h:]*=2.5
    return e,cv,w,D,size,t
class S:
    def __init__(s,slow):s.F=np.zeros(6);s.q=[deque() for _ in range(6)];s.slow=slow
    def feats(s,t,e,cv,D,size):
        X=np.zeros((6,10));P=np.zeros(6)
        for n in range(6):
            q=s.q[n]
            while q and q[0][0]<=t:q.popleft()
            bl=0;v=0;el=0
            for i,(fin,est,var,st) in enumerate(q):
                if i==0:el=max(0,t-st);bl+=max(est-el,.1*est);v+=var
                else:bl+=est;v+=var
            ex=e/SP[n]
            if n<5:m=bl+ex;vv=v+(cv*ex)**2;dl=LINK
            else:tx=size/BW;m=bl+tx+ex;vv=(cv*ex)**2;dl=RTT
            sl=D-dl;s2=np.log(1+vv/m**2)
            P[n]=norm.sf((np.log(sl)-np.log(m)+s2/2)/np.sqrt(s2)) if sl>0 else 1
            X[n]=[ex,cv,D,sl-m,sl/m,bl,len(q),el,SP[n],n==5]
        return X,P,
    def fin(s,t,n,w,size,k,N):
        sp=SP[n]*(s.slow if (s.slow and n==4 and k>=N//2) else 1)
        if n<5:st=max(t,s.F[n]);return st,st+w/sp,st+w/sp+LINK
        st=max(t,s.F[5]);up=st+size/BW;return st,up,up+RTT+w/sp
    def put(s,t,n,e,cv,w,size,k,N):
        st,f,c=s.fin(t,n,w,size,k,N);s.F[n]=f
        est=e/SP[n] if n<5 else size/BW
        s.q[n].append((f,est,(cv*est)**2 if n<5 else 0,st));return c
def run(kind,pol,seed,rho,shift,K,model,n=4000,W=50,mg=.02,eps=.02,theta=.5):
    rng=np.random.default_rng(seed);slow=.4 if shift=='slow' else 0
    e,cv,w,D,size,t=workload(kind,n,rho,rng,shift,K);s=S(slow);r2=np.random.default_rng(seed+10**6)
    miss=np.zeros(n);ch=np.zeros(n,int);pend=[];H=[deque(maxlen=W) for _ in range(6)];useF=np.zeros(6,bool);fr=[];XX=[];Y=[];PF=[];PL=[];off=[]
    H0=[deque(maxlen=W) for _ in range(6)]
    for i in range(n):
        SP[:]=SP0
        if shift=='resize' and i>=n//2:SP[:5]=SP0[[4,3,2,1,0]]*[.4,1,1,1,1]
        global RTT;RTT=.3 if (shift=='wan' and i>=n//2) else .06
        X,P=s.feats(t[i],e[i],cv[i],D[i],size[i]);pl=None
        if pol in('rf','chk','full') or (model is not None and pol=='rand'):pl=model(X)
        if pol in('chk','full'):
            k2=[]
            for z in pend:
                if z[0]<=t[i]:H[z[1]].append((z[2],z[3]))
                else:k2.append(z)
            pend=k2
            for q in range(6):
                if len(H[q])>=20:
                    dlt=np.mean(H[q],0);dd=dlt[0]-dlt[1]
                    if not useF[q] and dd>mg:useF[q]=True
                    elif useF[q] and dd<0:useF[q]=False
        if pol=='rr':c=i%5
        elif pol=='rand':c=r2.integers(6)
        elif pol=='cloud':c=5
        elif pol=='ll':c=int(np.argmin(X[:5,5]+X[:5,0]))
        elif pol=='oracle':
            f=[s.fin(t[i],q,w[i],size[i],i,n)[2] for q in range(6)];ok=[q for q in range(5) if f[q]<=t[i]+D[i]]
            c=min(ok,key=lambda q:f[q]) if ok else (5 if f[5]<=t[i]+D[i] else int(np.argmin(f)))
        else:
            p=P if pol=='form' else pl if pol=='rf' else np.where(useF,P,pl)
            p=p+1e-6*(X[:,5]+X[:,0]);ok=np.where(p[:5]<theta)[0]
            c=ok[np.argmin(p[ok])] if len(ok) else int(np.argmin(p))
            if pol=='chk' and r2.random()<eps:c=r2.integers(6)
        c=int(c)
        if pol in('chk','full') :
            tg=[c] if pol=='chk' else range(6)
            for q in tg:
                cc=s.fin(t[i],q,w[i],size[i],i,n)[2];y=float(cc>t[i]+D[i]);pend.append((min(cc,t[i]+D[i]),q,(pl[q]-y)**2,(P[q]-y)**2))
        if pol=='rand':
            for q in range(6):Y.append(float(s.fin(t[i],q,w[i],size[i],i,n)[2]>t[i]+D[i]))
            XX.append(X);PF.append(P);PL.append(pl if pl is not None else P)
        C=s.put(t[i],c,e[i],cv[i],w[i],size[i],i,n);miss[i]=C>t[i]+D[i];ch[i]=c;fr.append(useF.mean())
    h=n//2;o=dict(pol=pol,seed=seed,shift=shift,kind=kind,rho=rho,m1=miss[:h].mean(),m2=miss[h:].mean(),cloud=(ch==5).mean(),sw1=np.mean(fr[:h]),sw2=np.mean(fr[h:]))
    if pol=='rand':return o,np.vstack(XX),np.array(Y),np.concatenate(PF),np.concatenate(PL)
    return o
def traceK():
    k=pd.read_pickle('k.pkl');out=[]
    a=k[k.day<7];g=a.groupby('fid').duration.agg(['mean','std','count']);g=g[g['count']>=200]
    for src in(a,k[k.day>=7]):
        src=src[src.fid.isin(g.index)];c=src.fid.value_counts();c=c**.5;p=c/c.sum()  # sqrt-damped mix
        out.append(dict(f=p.index.values,p=p.values,s={x:src[src.fid==x].duration.values for x in p.index},m=g['mean'].to_dict(),cv=(g['std']/g['mean']).to_dict()))
    return out
class M:
    def __init__(s,rf,iso):s.T=[e.tree_ for e in rf.estimators_];s.x=iso.X_thresholds_;s.y=iso.y_thresholds_
    def __call__(s,X):
        X=np.asarray(X,np.float32);p=sum(T.predict(X)[:,1] for T in s.T)/len(s.T);return np.interp(p,s.x,s.y)
def fit(kind,K):
    XS=[];YS=[];
    for sd in range(900,908):
        _,X,Y,_,_=run(kind,'rand',sd,[.3,.5,.7,.85][sd%4],'none',K,None,n=2000);XS.append(X);YS.append(Y)
    XT=np.vstack(XS[:6]);YT=np.concatenate(YS[:6]);XC=np.vstack(XS[6:]);YC=np.concatenate(YS[6:])
    rf=RandomForestClassifier(40,min_samples_leaf=20,n_jobs=4,random_state=0).fit(XT,YT);rf.n_jobs=1
    iso=IsotonicRegression(out_of_bounds='clip',y_min=.001,y_max=.999).fit(rf.predict_proba(XC)[:,1],YC)
    return M(rf,iso)
