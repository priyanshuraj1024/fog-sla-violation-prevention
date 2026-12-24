import pandas as pd,numpy as np
d=pd.read_csv('/tmp/ecs/tr/AzureFunctionsInvocationTraceForTwoWeeksJan2021.txt')
d['day']=((d.end_timestamp-d.duration)//86400)
g=d.groupby(['app','func']).duration.agg(['count','mean'])
s=g[(g['count']>=1000)&(g['mean'].between(.05,2))].reset_index()[['app','func']];s['fid']=range(len(s))
k=d.merge(s,on=['app','func'])[['fid','day','duration']]
k.to_pickle('k.pkl')
