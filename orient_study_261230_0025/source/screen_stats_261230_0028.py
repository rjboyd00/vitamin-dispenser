from motion_261230_0027 import *
def preliminary(rows):
    for by in [lambda r:r['design'],lambda r:r['design'].split('.')[0],lambda r:r['design'].split('.')[1],lambda r:r['pill']]:
        for k,g in sorted(group(rows,by).items()):
            print(k,score(g),sum(int(r['near_aligned']) for r in g),sum(int(r['seated']) for r in g),round(np.median([float(r['lowest_deg']) for r in g]),2))
if __name__=='__main__':
    preliminary(get('screen'))
    print(choose())
