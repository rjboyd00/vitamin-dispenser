from refine_261229_1645 import *
if __name__=='__main__':
    narrow=bevel('narrow',-4,34,31,8,28,17)
    arm=bevel('contour',-4,34,31,8,28,17,-15.8)
    slant=bevel('slant',-6,35,31.5,8.2,28,15)
    shallow=bevel('entry',-2,34,30.4,8.6,28.5,15)
    cases=[arm,staged(arm,'_rest'),staged(narrow,'_rest'),active(arm,1.9,'_y',1,1,18),active(slant,1.9,'_y',1,1,18),active(shallow,1.9,'_y',1,1,18)]
    for i,(amp,side,hz) in enumerate([(1.9,1,18),(1.4,1,17),(2.6,1,18),(1.8,1.6,17),(2,1,24),(2.8,1.25,26),(3.1,1,15),(1.05,2.2,14)]):
        cases.append(active(narrow,amp,'_y'+str(i),side,1,hz))
    batch(cases,list(range(33,49)),2,'motion',8)
