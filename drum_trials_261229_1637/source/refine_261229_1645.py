from geometry_261229_1645 import *
def bevel(name,x=-5,z=36,lip=30,wide=8,floor=28,upper=17,paddle=None):
    c=guide(name,x,z,floor,paddle,0,wide,upper=upper)
    c['right'][1][1]=lip
    if paddle:c['paddle']=[[paddle-2,41],[paddle+1.2,43],[paddle+1.2,44],[paddle-2,46]]
    return c
if __name__=='__main__':
    bay=guide('bay',-5,39,28,None,wide=9,upper=17)
    shelter=bevel('shelter',-5,36,31,8,28,16,-15)
    deep=bevel('deep',-7.8,37,30,9,27,17)
    narrow=bevel('narrow',-4,34,31,8,28,17)
    paddle=bevel('elbow_arm',-5,39,34,8.8,27,17,-15.8)
    batch([bay,dict(bay,name='bay_arm',paddle=paddle['paddle'],paddle_y=0),shelter,deep,narrow,paddle,
        active(bay,1.9,'_y',1,1,18),active(shelter,1.9,'_y',1,1,18),active(deep,1.9,'_y',1,1,18),
        active(paddle,1.9,'_y',1,1,18),active(narrow,1.9,'_y',1,1,18),
        active(deep,2.2,'_x',1,0,16),active(narrow,2.2,'_x',1,0,16),active(paddle,2.2,'_x',1,0,16)],
        list(range(17,33)),2,'refined',8)
