from lift_261230_1537 import *
import solo_261230_1536 as solo
if __name__=='__main__':
    from dataclasses import replace
    orig=designs
    def mirrored():
        for k in orig():
            key='v'+k[1:]
            cases[key]=replace(cases[k],relief=-3.6)
            yield key
    import lift_261230_1537 as study
    study.designs=mirrored
    study.scout('mirror')
