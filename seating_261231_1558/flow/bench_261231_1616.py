from fixture_261231_1615 import *
lib=Catalog()
for what in ['hopper','stairs','drum','line']:
 for n in [1,5]:
  now=time.time()
  z=Scene(Design(what),[lib.rows[12519]]*n,lib)
  start=time.time()
  code,x,s=z.motion(38284,'pile')
  print(what,n,z.model.ngeom,round(start-now,4),round(time.time()-start,3),code,s.round(3),x[-1,-7:-4] if x is not None else '?',flush=True)
