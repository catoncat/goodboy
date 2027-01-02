"""Public negative control. No finite number of additive control states suffices."""
def make():
    def query(word):
        used=low=0
        for c in word:
            used+=1-2*c
            low=min(low,used)
        return word.count(1)+low
    def step(depth,c):
        if c==0: return depth+1,0
        return max(0,depth-1),int(depth>0)
    return 2,query,0,step
