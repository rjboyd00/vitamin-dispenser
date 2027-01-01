from axial_261229_1826 import case, batch
if __name__=='__main__':
    cfgs=[]
    for width,amp,group in [(24.6,.20,'full'),(23.4,.60,'mid'),(22,1.25,'short')]:
        cfgs.extend([case(group+'_fixed',width),case(group+'_zero',width,locked=False),
                     case(group+'_sync',width,amp),case(group+'_reverse',width,amp,phase=180),
                     case(group+'_late',width,amp,12,(.335,.535)),
                     case(group+'_slow',width,amp,6,(.14,.53))])
    cfgs.extend([case('full_gentle',24.6,.10,18),case('short_half',22,.65,18)])
    batch(cfgs,list(range(301,341)),1,'screen',8)
