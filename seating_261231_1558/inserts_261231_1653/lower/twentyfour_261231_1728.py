def reject(ids,pairs,anchors):
    graph={i:set() for i in ids}
    for i,j in pairs:
        graph[i].add(j)
        graph[j].add(i)
    def single(assignment):
        queue=[i for i,k in assignment.items() if k.bit_count()==1]
        while queue:
            i=queue.pop()
            k=assignment[i]
            for j in graph[i]:
                if assignment[j]&k:
                    assignment[j]^=k
                    if not assignment[j]:return False
                    if assignment[j].bit_count()==1:queue.append(j)
        return True
    a={i:(1<<len(anchors))-1 for i in ids}
    for j,i in enumerate(anchors):a[i]=1<<j
    while single(a):
        change=False
        for i,k in a.items():
            if k.bit_count()!=2:continue
            b=k&-k
            for bit in [b,k^b]:
                trial=a.copy()
                trial[i]=bit
                if not single(trial):
                    a[i]^=bit
                    change=True
                    break
            if change:break
        if not change:return False
    return True
