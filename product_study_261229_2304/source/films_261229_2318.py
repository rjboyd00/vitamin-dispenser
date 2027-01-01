"""Record first turns for both common and screen-chosen setups on fill 2401."""
if __name__=='__main__':
    from closed_261229_2317 import sealed,run,model,choose
    groups=[[model(p,'common'),model(p,v)] for p,v in choose().items() if p!='far5']
    run(sealed(groups),[2401],1,'closedfilms',2,True)
