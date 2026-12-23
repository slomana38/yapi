"""Find an 8×8 checkerboard around a user-selected point, entirely offline."""
import numpy as np
from tani import grid_box, squares, EDGE


def _runs(gray,point):
    # Lines spanning much of the board outweigh short edges on pieces.
    h,w=gray.shape
    strength=np.zeros(w)
    strength[1:-1]=np.minimum(abs(gray[:,2:]-gray[:,:-2]),45).mean(0)
    idx=np.flatnonzero((strength[1:-1]>strength[:-2]) &
                       (strength[1:-1]>=strength[2:]))+1
    idx=np.sort(idx[np.argsort(strength[idx])[-85:]])
    if len(idx)<7:
        return []
    left,right=np.triu_indices(len(idx),1)
    delta=(idx[right]-idx[left])/6
    origin=idx[left]-delta
    ok=(delta>=29)&(origin<=point)&(origin+8*delta>=point)&(origin>=-4)&(origin+8*delta<=w+4)
    origin,delta=origin[ok],delta[ok]
    if not len(delta):
        return []
    positions=np.rint(origin[:,None]+delta[:,None]*np.arange(1,8)).astype(int)
    peaks=np.max([strength[positions+d] for d in (-2,-1,0,1,2)],axis=0)
    weights=np.sort(peaks,axis=1)[:,:6].mean(1)
    runs=[]
    for i in np.argsort(-weights):
        if weights[i]<1:
            break
        start,side=round(origin[i]),round(8*delta[i])
        if not any(abs(x-start)<5 and abs(n-side)<9 for x,n,_ in runs):
            runs.append((start,side,weights[i]))
        if len(runs)>=28:
            break
    return runs


def _check(image,rect):
    x,y,end,bottom=rect
    if min(end-x,bottom-y)<234:
        return None
    patch=image.crop(rect)
    bounds=grid_box(patch)
    if bounds is None:
        return None
    a=squares(patch.crop(bounds),False)
    colors=np.median(a[:,EDGE],axis=1)
    parity=(np.arange(64)//8+np.arange(64)%8)%2
    pair=np.array([np.median(colors[parity==p],axis=0) for p in (0,1)])
    diff=np.max(abs(pair[0]-pair[1]))
    good=np.max(abs(colors-pair[parity]),axis=1)<max(20,diff*.46)
    coverage=good.reshape(8,8)
    if diff<18 or good.sum()<54 or min(coverage.sum(0).min(),coverage.sum(1).min())<4:
        return None
    l,t,r,b=bounds
    return (x+l,y+t,x+r,y+b)


def locate(image,first,last):
    """Return validated physical bounds or None. Never replace a good area on failure."""
    x,x2=sorted((first[0],last[0]))
    y,y2=sorted((first[1],last[1]))
    cx,cy=(x+x2)//2,(y+y2)//2
    if min(x2-x,y2-y)>=234:
        exact=_check(image,(x,y,x2,y2))
        if exact:
            return exact
    gray=np.asarray(image.convert('L'),dtype=np.float32)
    xs=_runs(gray,cx)
    ys=_runs(gray.T,cy)
    candidates=[]
    for l,w,v in xs:
        for t,h,u in ys:
            if abs(w-h)>max(9,.016*w):
                continue
            if max(x2-x,y2-y)>100 and not .65*w<max(x2-x,y2-y)<1.45*w:
                continue
            pad=max(5,round(w*.012))
            rect=(max(0,l-pad),max(0,t-pad),min(image.width,l+w+pad),min(image.height,t+h+pad))
            candidates.append((u+v,rect))
    for _,rect in sorted(candidates,reverse=True)[:14]:
        box=_check(image,rect)
        if box and box[0]<=cx<=box[2] and box[1]<=cy<=box[3]:
            return box
    return None

