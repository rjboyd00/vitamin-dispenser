from sweep_261229_1833 import blade,case,batch
def designs():
    return [case(n+suffix,23.4,a,blade=b)
            for n,b in [('plain',None),('nudge',blade('right',3.5)),('sweep',blade('left',0,limit=.055))]
            for suffix,a in [('',0.),('_slide',.60)]]

if __name__=='__main__':batch(designs(),range(801,865),5,'comparison',10)
