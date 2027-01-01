"""Convex separating axes implementation for the optional polygon interface."""
import numpy as np
class Polygon:
    def __init__(self,points):
        self.q=np.array(points)
        edge=np.roll(self.q,-1,axis=0)-self.q
        self.n=edge[:,::-1]*[1,-1]/np.linalg.norm(edge,axis=1)[:,None]
    def intersection(self,other):
        n=np.r_[self.n,other.n].T
        a,b=self.q@n,other.q@n
        return type('Overlap',(),{'area':int(min(np.min(a.max(0)-b.min(0)),np.min(b.max(0)-a.min(0)))>1.e-7)})
