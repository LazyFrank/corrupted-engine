"""Fit one translation on four frames and evaluate only the other twelve."""
import numpy as np

def align(frames,box,tiles):
    x,y,r,b=box
    train=[0,4,8,12]
    test=[i for i in range(16) if i not in train]
    rng=np.random.default_rng(42)
    xs=[];ys=[];ts=[];rgb=[]
    for i in train:
        iy,ix=np.where(tiles[i,:,:,3]>0)
        indices=rng.choice(len(iy),128,replace=False)
        xs.extend(ix[indices]+x);ys.extend(iy[indices]+y)
        ts.extend([i]*len(indices));rgb.extend(tiles[i,iy[indices],ix[indices],:3])
    xs,ys,ts,rgb=map(np.asarray,(xs,ys,ts,rgb))
    def search(cx,cy,span,step):
        shifts=[(dx,dy) for dx in range(cx-span,cx+span+1,step)
                for dy in range(cy-span,cy+span+1,step)
                if 0<=x+dx and r+dx<=960 and 0<=y+dy and b+dy<=960]
        def err(dx,dy):
            return np.abs(frames[ts,ys+dy,xs+dx].astype(np.int16)-rgb).mean()
        return min(shifts,key=lambda p:(err(*p),abs(p[0])+abs(p[1])))
    dx,dy=search(*search(0,0,96,8),7,1)
    def evaluate(u,v):
        scores=[]
        for i in test:
            mask=tiles[i,:,:,3]>0
            a=frames[i,y+v:b+v,x+u:r+u][mask]
            scores.append(float(np.abs(a.astype(np.int16)-tiles[i,mask,:3]).mean()))
        return round(float(np.mean(scores)),3)
    return dict(dx=dx,dy=dy,fixed=evaluate(0,0),moved=evaluate(dx,dy))
