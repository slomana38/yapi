"""Offline, position-independent piece classifier. No board coordinates as features."""
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from tani import EDGE
from hafiza import occupancy

TYPES='KQRBNP'
Y,X=np.indices((48,48))
REGION=(X>2)&(X<45)&(Y>1)&(Y<46)&~(((X<11)|(X>36))&((Y<14)|(Y>34)))


def normalize(x):
    return x/np.maximum(.001,np.linalg.norm(x,axis=-1,keepdims=True))


def describe(a,noise=10):
    """Contrast-normalised silhouette, oriented gradients, aspect and colour."""
    a=np.asarray(a,dtype='f')
    bg=np.median(a[:,EDGE],axis=1)
    d=np.abs(a-bg[:,None,None,:]).max(3)*REGION
    # Ignore isolated coordinate glyphs and textured borders outside the piece.
    d[:,:,:5]=0
    d[:,:,43:]=0
    scale=np.maximum(16,np.percentile(d,96,axis=(1,2)))[:,None,None]
    floor=np.minimum(.48,np.maximum(.14,(noise-2)/scale))
    strength=np.clip((d/scale-floor)*1.9,0,1).astype('f')
    desc=[]
    tones=[]
    for image,m,delta in zip(a,strength,d):
        active=m>.40
        rows=np.flatnonzero(active.sum(1)>=3)
        cols=np.flatnonzero(active.sum(0)>=3)
        if len(cols):
            # A rank label on the outer file can form a separate small island.
            parts=np.split(cols,np.flatnonzero(np.diff(cols)>2)+1)
            cols=max(parts,key=len)
        if not len(rows) or not len(cols):
            rows=cols=[1,46]
        y0,y1=rows[0],rows[-1]+1
        x0,x1=cols[0],cols[-1]+1
        w,h=x1-x0,y1-y0
        def sample(arr):
            patch=Image.fromarray(arr[y0:y1,x0:x1].astype('f'))
            return np.asarray(patch.resize((32,32),Image.Resampling.BILINEAR))
        fg=sample(m)
        luma=sample(image.mean(2))
        pixels=image[delta>max(18,noise)].mean(1)
        inner=image[17:34,18:30].mean()
        tones.append(.72*np.percentile(pixels,70)+.28*inner if pixels.size else inner)
        fill=fg>.38
        outline=np.maximum.accumulate(fill,1)&np.maximum.accumulate(fill[:,::-1],1)[:,::-1]
        dy,dx=np.gradient(luma)
        mag=np.hypot(dx,dy)
        bins=(np.arctan2(dy,dx)*8/np.pi)%8
        hist=np.maximum(0,1-np.abs((bins[:,:,None]-np.arange(8)+4)%8-4))*mag[:,:,None]
        hist=hist.reshape(4,8,4,8,8).sum((1,3))
        hog=normalize(hist).ravel()
        def pool(b):
            return b.reshape(8,4,8,4).mean((1,3)).ravel()
        shape=np.r_[pool(outline),outline.mean(1),outline.mean(0)]
        asym=np.abs(outline.astype('f')-outline[:,::-1]).mean()
        geom=np.array([w/36,h/36,w/max(1,h),asym*3])
        desc.append(np.r_[normalize(shape)*1.25,normalize(hog),normalize(pool(fg))*.58,
                          normalize(pool(mag))*.65,geom*.64])
    return np.asarray(desc,dtype='f'),np.array(tones)


@lru_cache(maxsize=1)
def prototypes():
    """Render independent reference glyphs from local Windows system fonts."""
    samples=[]
    labels=[]
    for family in ('seguisym.ttf','msgothic.ttc'):
        for size in (76,88):
            try:
                font=ImageFont.truetype(family,size)
            except OSError:
                continue
            for glyphs in ('♚♛♜♝♞♟','♔♕♖♗♘♙'):
                if len({bytes(font.getmask(ch)) for ch in glyphs})!=6:
                    continue
                for stroke,body,edge in ((1,25,25),(4,235,235),(2,245,25)):
                    for p,g in zip(TYPES,glyphs):
                        im=Image.new('RGB',(96,96),(137,151,132))
                        draw=ImageDraw.Draw(im)
                        x,y,r,b=draw.textbbox((0,0),g,font=font)
                        draw.text(((96-x-r)//2,(96-y-b)//2),g,font=font,fill=(body,)*3,
                                  stroke_width=stroke,stroke_fill=(edge,)*3)
                        samples.append(np.asarray(im.resize((48,48),Image.Resampling.LANCZOS)))
                        labels.append(p)
    if not samples:
        return None
    # Both left-facing and right-facing knights occur in common chess sets.
    mirrored=np.asarray(samples)[:,:,::-1]
    return np.concatenate((describe(samples)[0],describe(mirrored)[0])),np.array(labels*2)


def distances(x,bank):
    vectors,labels=bank
    dist=(x*x).sum(1)[:,None]+(vectors*vectors).sum(1)[None,:]-2*np.einsum('ik,jk->ij',x,vectors)
    return np.stack([dist[:,labels==p].min(1) for p in TYPES],axis=1)


def predict(frame):
    amounts,noise=occupancy(frame)
    ids=np.flatnonzero(amounts>=.032)
    result=['.']*64
    if not len(ids) or prototypes() is None:
        return ''.join(result),list(map(int,ids))
    x,tones=describe(frame[ids],noise)
    scores=distances(x,prototypes())
    # Knights have a strongly asymmetric profile. A symmetric mitre is taller
    # and narrower than the crown of a king.
    symmetric=x[:,-1]<.18
    scores[symmetric,TYPES.index('N')]+=.22
    narrow=symmetric&(x[:,-2]<.50)&(x[:,-3]>.65)
    scores[narrow,TYPES.index('B')]-=.16
    # Split foreground tones using the two groups in this frame, not the square colour.
    low,high=np.percentile(tones,[10,90])
    for _ in range(5):
        white=tones>(low+high)/2
        if white.all() or not white.any():
            break
        low,high=np.median(tones[~white]),np.median(tones[white])
    # Compare two crown-like candidates jointly when one is clearly more
    # king-like. No inventory constraint is imposed on other pieces.
    for side in (white,~white):
        pair=np.flatnonzero(side & (scores.argmin(1)<2) & (scores[:,:2].max(1)<1.3))
        if len(pair)!=2:
            continue
        diff=scores[pair,1]-scores[pair,0]
        king,queen=pair[np.argsort(-diff)]
        if (np.ptp(diff)>.17 and max(diff)>.14 and min(diff)<.08
                and scores[queen,2:].min()-scores[queen,1]>.12):
            scores[queen,0]+=.18
    errors=[]
    for i,d,t in zip(ids,scores,tones):
        j,k=d.argsort()[:2]
        piece=TYPES[j]
        result[i]=piece if t>(low+high)/2 else piece.lower()
        if (amounts[i]<.07 or high-low<35 or abs(t-(low+high)/2)<.10*(high-low)
                or d[j]>.88 or d[k]-d[j]<.065):
            errors.append(int(i))
    return ''.join(result),errors


def royal_check(a,board,noise):
    """Independently check a proposed K/Q assignment before learning its labels."""
    if prototypes() is None:
        return False
    for k,q in [('K','Q'),('k','q')]:
        if board.count(k)!=1 or board.count(q)!=1:
            continue
        tiles=a[[board.index(k),board.index(q)]]
        x,_=describe(tiles,noise)
        d=distances(x,prototypes())
        correct=d[0,0]+d[1,1]
        swapped=d[0,1]+d[1,0]
        if swapped-correct<.105 or max(d[0,0],d[1,1])>1.1:
            return False
    return True

