"""Change one input class at a time. Reuse the first 20 initial fills of the comparison."""
from comparison_261229_1835 import designs,batch
def settings():
    return {'nominal':{},'dt025':dict(step=.00025),'stiff':dict(contact=.001),
            'soft':dict(contact=.0025),'smooth':dict(mu=.15),'rough':dict(mu=.45),
            'roll':dict(rolling=.03),'lowshake':dict(shake=1.4),'static':dict(shake=0.)}
def configs():
    return [dict(c,name=tag+'__'+c['name'],**params) for tag,params in settings().items() for c in designs()]
if __name__=='__main__':batch(configs(),range(801,821),1,'sensitivity',9)
