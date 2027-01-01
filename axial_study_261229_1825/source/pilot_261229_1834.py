from sweep_261229_1833 import case,blade,batch
def pilot():
    configs=[case('fixed',23.4)]
    for side,ends in [('left',[-4,0,3.8]),('right',[3.5,0,-5])]:
        for n,end in enumerate(ends):
            configs.append(case(side+str(n),23.4,blade=blade(side,end)))
        configs.append(case(side+'_light',23.4,blade=blade(side,ends[1],limit=.055)))
        configs.append(case(side+'_late',23.4,blade=blade(side,ends[1],start=.21,dur=.135)))
        configs.append(case(side+'_high',23.4,blade=blade(side,ends[1],bottom=24.5)))
    return configs
if __name__=='__main__':batch(pilot(),range(701,725),1,'pilot',10)
