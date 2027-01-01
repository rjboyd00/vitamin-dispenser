"""Retrofit the prior inlet pilot's shrouded sliding rear extensions to the line-wing study.
Adapted from inlet/pilot_261231_2027/guard_261231_2039.py. Drive and detection identical.
"""
from solver_270101_1229 import *
beta=math.radians(115)
slope=.16
amp=math.hypot(1.25*math.sin(beta)-2.70*slope,1.25*math.cos(beta))
shift=4.75
edge,front,rear,end=-70.15,-73.2-shift,-77.2-shift,-80.6-shift

class Setback(Study):
    def track(self):
        super().track()
        old,=[k for k,g in enumerate(self.static) if 'pos="0 -75.2 43.5" size="31 2 44.5"' in g]
        self.static.pop(old)
        def tag(item,name):
            return item.replace('<geom ',f'<geom name="{name}" ')
        def fixed(name,x,y,z):
            b=np.array([x,y,z])
            self.static.append(tag(box(b.mean(1),np.ptp(b,axis=1)/2),name))
        # Fill the rear extension without changing the upstream bottle, hopper, or sidewall interface.
        fixed('bedext',[-16,16],[front,-73.20],[-1,1])
        fixed('headext',[-31,31],[front,-73.20],[41.,88])
        for j,s in enumerate((-1,1)):
            fixed('flank'+str(j),[s*9.65,s*16],[front,-73.20],[1,41.])
        fixed('sill',[-31,31],[rear,front],[-1,2.60])
        fixed('pier',[-1.05,1.05],[rear,front],[2.60,88])
        fixed('cap',[-11,11],[-85.5-shift,-84.5-shift],[1,31])
        for j,z in enumerate(((1,2),(30,31))):
            fixed('skin'+str(j),[-11,11],[-84.5-shift,rear],z)
        for j,(s,z0) in enumerate(((-1,22.83),(1,22.155))):
            def top(x,y):
                return z0+min(x-1.4,3.63)+slope*(y-edge)
            v=[[s*x,y,z]for x in (1.4,5.03,9.45)for y in (end,edge)for z in (4.2,top(x,y))]
            tail=tag(self.hull(v),f'tail{j}')
            assert self.mechanism[j].endswith('</body>') and f'name="{"lr"[j]}y"' in self.mechanism[j]
            self.mechanism[j]=self.mechanism[j].replace('</body>',tail+'</body>')
            fixed('jamb'+str(j),[s*9.80,s*31],[rear,front],[2.60,88])
            fixed('side'+str(j),[s*10,s*11],[-84.5-shift,rear],[2,30])
            for k,xspan in enumerate(((1.05,5.03),(5.03,9.80))):
                hood=[[s*x,y,z]for x in xspan for y in (rear,front)
                      for z in (top(x,y)+amp+.45,88)]
                self.static.append(tag(self.hull(hood),f'hood{j}_{k}'))
if __name__=='__main__':
    output([(row,Setback,float(row['us'])) for row in archives() if row['arm'] in ('stock','shelf')],
          'setback_270101_1231.csv')

