from paired_261231_1722 import *
def packed():
 return np.array([rot(j,a) for j in range(3)for a in [2.,4.,6.,9.,12.,17.,18.,19.,20.,22.,24.,27.,29.,31.,34.,36.,40.,42.]]+[rot(2,b)@rot(j,a)for b in [9.,27.,45.]for j in [0,1]for a in [5.,10.,15.,32.,60.]])
def angular():
 return np.array([rot(2,b)@rot(0,a)@rot(1,c)for b in np.arange(0,90.,6.) for a in np.arange(-6.,42.,6.) for c in [-15.,-7.,0.,7.,15.,30.,60.]])
def improve_graph(file):
 axial='moving' in file
 src=np.load(file)
 ids=src['ids']
 dim=src['dim']
 G=np.unpackbits(src['A'],axis=1)[:,:len(ids)].copy()
 print('init',G.mean(),flush=True)
 lib=Catalog(extended=True)
 simple=packed(); tilt=angular()
 start=time.time()
 for j,i in enumerate(ids):
  s=lib.rows[i]['shape']
  poses=tilt if s in ['triangle','diamond','pentagon','hexagon'] else simple
  if s not in ['triangle','diamond','pentagon','hexagon'] and G[j].mean()<.34:continue
  sizes,planes,_=prep(lib,i,poses)
  improve(G,j,dim,sizes,planes,PERM,.00002,axial)
  if j%500==0:print(j,len(ids),round(time.time()-start,2),G.mean(),flush=True)
 name=('axialrich' if axial else 'fixedrich')+datetime.now().strftime('_%y%m%d_%H%M.npz')
 with open(name,'xb')as fp:np.savez_compressed(fp,ids=ids,A=np.packbits(G,axis=1),dim=dim)
 print(name,G.mean(),flush=True)
 from walk_261231_1724 import trial
 trial(name,70)
if __name__=='__main__':improve_graph(sys.argv[1])
