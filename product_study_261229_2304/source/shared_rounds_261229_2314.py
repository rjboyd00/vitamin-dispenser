"""Compare two round profiles with a shared guide, a shared drum, or neither."""
from batch_261229_2305 import run,model

def group(p):
    def build(tag,drum,guide):
        c=model(p,'edge',name=tag,step=.000125)
        for k in ('span','seat','r','flare','flare_z'):
            c[k]=model(drum,'edge')[k]
        c.update(guide=bool(guide), lane=model(guide,'edge')['lane'] if guide else 30.4)
        return c
    variants=[build('dedicated',p,p),build('unguided',p,None)]
    if p=='far5':
        variants.extend([build('covers9',p,'adderall'),build('all9','adderall','adderall')])
    return variants

if __name__=='__main__':
    run([group('far5'),group('adderall')],range(2801,2811),2,'rounds',9)
