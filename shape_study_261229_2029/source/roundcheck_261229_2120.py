"""Independent tablet comparison, plus a matched half-step rerun."""
from edge_261229_2118 import profiles,run
def choices():
    arms=profiles()
    return [arms[0],arms[2]]
if __name__=='__main__':
    run([choices()],range(1601,1617),2,'roundcheck',4)
    run([[dict(c,step=.000125) for c in choices()]],range(1601,1609),1,'roundfine',4)
