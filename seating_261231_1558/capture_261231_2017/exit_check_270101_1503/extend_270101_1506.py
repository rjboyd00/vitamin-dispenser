from shadow_270101_1505 import *
events=pd.read_csv(OUT/'timed_270101_1506.csv')
rows=[];data={}
with np.load(OUT/'outlet_270101_1506.npz')as d:
    for r in events.itertuples(index=False):
        row,a=make(r,d);rows.append(row);data.update(a)
obs=pd.DataFrame(rows)
print(pd.crosstab(obs.lower,obs.bodies_visible))
obs.to_csv(OUT/'observed_270101_1506.csv',index=False,mode='x')
with open(OUT/'shadow_270101_1506.npz','xb')as f:np.savez_compressed(f,**data)
