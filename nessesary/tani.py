from copy import copy
import numpy as np
from PIL import Image
from konum import START


def grid_box(image):
    """Fit seven alternating internal boundaries per axis within the selected region."""
    # Select the channel with the strongest alternating pattern at tile edges.
    rgb=np.asarray(image.convert('RGB'))
    h,w=rgb.shape[:2]
    if min(h,w)<64:
        return None
    y,x=np.indices((8,8))
    colors=rgb[((y+.5)*h/8).astype(int),((x+.12)*w/8).astype(int)]
    delta=np.median(colors[(x+y)%2==0],axis=0)-np.median(colors[(x+y)%2==1],axis=0)
    gray=rgb[:,:,np.abs(delta).argmax()].astype(np.float32)
    ranges=[]
    for data in (gray,gray.T):
        height,width=data.shape
        sign=(1-2*(np.arange(height)*8//height%2)).astype(np.float32)
        profile=(data*sign[:,None]).mean(axis=0)
        edges=np.convolve(np.diff(profile),[.5,1,.5],mode='same')
        points=[]
        for k in range(1,8):
            left,right=int(width*(k-.42)/8),int(width*(k+.42)/8)
            peak=left+abs(edges[left:right]).argmax()
            if abs(edges[peak])>=8:
                points.append((k,peak+1,np.sign(edges[peak])*(-1)**k))
        if len(points)<5:
            return None
        # Reject unrelated borders and tolerate a highlighted file or rank.
        candidates=[]
        for i,(a,x,pol) in enumerate(points):
            for b,y,other in points[i+1:]:
                step=(y-x)/(b-a)
                if pol!=other or not .89*width<=step*8<=1.04*width:
                    continue
                good=[(j,v) for j,v,d in points if d==pol and abs(v-x-(j-a)*step)<=max(2,width*.003)]
                candidates.append(good)
        fit=max(candidates,key=len,default=[])
        if len(fit)<5:
            return None
        step,begin=np.polyfit(*zip(*fit),1)
        end=begin+8*step
        if begin < -width*.018 or end>width*1.018:
            return None
        ranges.append((max(0,round(begin)),min(width,round(end))))
    (x,x2),(y,y2)=ranges
    if abs((x2-x)-(y2-y))>max(4,.022*(x2-x)):
        return None
    return (x,y,x2,y2)


def squares(image,reverse):
    im=image.convert('RGB').resize((384,384),Image.Resampling.LANCZOS)
    a=np.asarray(im,dtype=np.float32).reshape(8,48,8,48,3).transpose(0,2,1,3,4).reshape(64,48,48,3)
    return a[::-1] if reverse else a


Y,X=np.mgrid[:48,:48]
EDGE=((X<4)|(X>=44)) & (Y>=8) & (Y<40)
AREA=(X>=3)&(X<45)&(Y>=3)&(Y<45)&~(((X<9)|(X>=39))&((Y<10)|(Y>=38)))
CY,CX=np.mgrid[:40,:40]
CMASK=~(((CX<6)|(CX>=34))&((CY<7)|(CY>=33)))


def features(a,noise=10):
    bg=np.median(a[:,EDGE],axis=1)
    rgb=a[:,AREA]
    delta=np.max(abs(rgb-bg[:,None,:]),axis=2)
    mask=np.clip((delta-noise)/18,0,1)
    return rgb,mask,bg


def contours(a,noise=10):
    # Max RGB gradient normalized per tile keeps low-contrast pieces readable without coordinate noise.
    dx=np.max(np.abs(a[:,1:-1,2:]-a[:,1:-1,:-2]),axis=-1)
    dy=np.max(np.abs(a[:,2:,1:-1]-a[:,:-2,1:-1]),axis=-1)
    g=np.maximum(dx,dy)[:,3:43,3:43]*CMASK
    floor=max(8.0,min(22.0,noise*.65))
    above=np.maximum(0.0,g-floor)*CMASK
    peak=np.percentile(above[:,CMASK],98,axis=1)
    scale=np.maximum(14.0,peak)
    m=np.where(peak[:,None,None]>=8.0,np.clip(above/scale[:,None,None],0,1),0.0)
    m=m.reshape(-1,20,2,20,2).mean((2,4))
    return m.reshape(len(m),-1)

def contour_scores(reference,query):
    denom=np.maximum(reference,query).sum(1)
    return np.where((reference.sum(1)<1.5)|(query.sum()<1.5),1.0,
                    np.abs(reference-query).sum(1)/np.maximum(1e-6,denom))


class Reader:
    def __init__(self,reference):
        self.reference=reference
        self.labels=np.array(list(START))
        # Estimate the texture floor using the 32 empty opening squares.
        # Discard outliers such as coordinate labels and a stray pointer.
        rgb,_,bg=features(reference[16:48])
        variation=np.max(abs(rgb-bg[:,None,:]),axis=2)
        tails=np.percentile(variation,99,axis=1)
        self.noise=float(np.clip(np.percentile(tails,90)+2,10,38))
        self.edges=contours(reference,self.noise)
        self.rgb,self.mask,self.bg=features(reference,self.noise)
        self.ids=np.where(self.labels!='.')[0]
        if np.min(self.mask[self.ids].mean(1))<.085 or np.max(self.mask[self.labels=='.'].mean(1))>.025:
            raise ValueError('Başlangıç dizilimi tanınamadı. Tahtayı kenarlıksız seçin.')
        # In the canonical orientation the lower pawns should be lighter.
        def brightness(group):
            pixels=self.rgb[group][self.mask[group]>.65]
            return float(pixels.mean()) if pixels.size else 0
        contrast=brightness(slice(48,56))-brightness(slice(8,16))
        if contrast<18:
            raise ValueError('Tahta yönünü kontrol edin. Beyaz taşlar daha açık renkte olmalı.')
        # Check whether the empty squares preserve the alternating pattern.
        bg=self.bg.reshape(8,8,3)
        light,dark=[bg[2:6,side::2][::2].mean((0,1)) for side in (0,1)]
        expected=np.array([light if (i//8+i%8)%2==0 else dark for i in range(64)])
        if np.max(abs(light-dark))<18 or (np.max(abs(self.bg-expected),axis=1)>36).sum()>4:
            raise ValueError('Kare renkleri tutarsız. Sade, iki renkli bir tahta seçin.')
        self.bg=expected
        from siniflandir import royal_check
        if not royal_check(reference,START,self.noise):
            raise ValueError('Şah ve vezir yerleşimi doğrulanamadı.')
        # Validate against another sample where the opening provides one.
        board,errors=self.read(reference)
        if board!=START or errors:
            raise ValueError('Şablonlar ayırt edilemiyor. Daha büyük ve sade bir tahta deneyin.')
        for piece in 'prnbPRNB':
            for i in np.where(self.labels==piece)[0]:
                scores=self.dist(self.rgb[i],self.mask[i])
                same=min(scores[(self.labels[self.ids]==piece)&(self.ids!=i)])
                alternate=min(scores[self.labels[self.ids]!=piece])
                if same>.36 or alternate-same<.055:
                    if self.repeated_shape(i):
                        continue
                    raise ValueError('Aynı taşların görüntüleri tutarsız. Seçimi ve yönü kontrol edin.')

    def repeated_shape(self,i):
        # The background may hide white highlights on one square but not its twin.
        p=self.labels[i]
        scores=contour_scores(self.edges[self.ids],self.edges[i])
        same=(self.labels[self.ids]==p)&(self.ids!=i)
        rivals=np.array([k!=p and k.isupper()==p.isupper() for k in self.labels[self.ids]])
        if not same.any() or not rivals.any():
            return False
        d=scores[same].min()
        return d<.30 and d+.11<scores[rivals].min()

    def dist(self,rgb,mask):
        a=self.mask[self.ids]
        overlap=np.minimum(a,mask)
        diff=np.clip((np.max(abs(self.rgb[self.ids]-rgb),axis=2)-12)/155,0,1)
        return (abs(a-mask)+diff*overlap).sum(1)/np.maximum(1,np.maximum(a,mask).sum(1))

    def refine(self,tile,scores):
        # Compare small translations only for uncertain tiles. Mask wrapping
        # never reaches the central sample area.
        shifted=np.stack([np.roll(tile,(y,x),axis=(0,1))
                          for x in (-1,0,1) for y in (-1,0,1) if x or y])
        rgb,masks,_=features(shifted,self.noise)
        for pixels,mask in zip(rgb,masks):
            scores=np.minimum(scores,self.dist(pixels,mask))
        if .31<scores.min()<.45:
            # Fractional alignment for resized pieces on contrasting backgrounds.
            def half_shift(img,offset,axis):
                return (np.roll(img,offset//2,axis)+np.roll(img,(offset+1)//2,axis))*.5
            samples=np.stack([half_shift(half_shift(tile,x,1),y,0)
                              for x in range(-2,3) for y in range(-2,3) if x%2 or y%2])
            pixels,masks,_=features(samples,self.noise)
            for pix,m in zip(pixels,masks):
                scores=np.minimum(scores,self.dist(pix,m))
        return scores

    def highlights(self,a):
        # Estimate a yellow overlay relative to each square's normal colour.
        bg=np.median(a[:,EDGE],axis=1)
        change=bg-self.bg
        tint=change[:,0]-change[:,2]
        yellow=(tint>26)&(change[:,2]<-8)&(change[:,0]>-16)
        green=(change[:,1]-change[:,2]>28)&(change[:,2]<-22)&(change[:,1]>-20)
        # Exclude the red check glow and selected red squares.
        ids=np.flatnonzero((yellow|green)&(change[:,0]-change[:,1]<38))
        return tuple(int(i) for i in ids) if len(ids)==2 else ()

    def recolor(self,a):
        # Identify the two square backgrounds independently of the pieces.
        bg=np.median(a[:,EDGE],axis=1)
        parity=(np.arange(64)//8+np.arange(64)%8)%2
        colors=np.stack([np.median(bg[parity==i],axis=0) for i in (0,1)])
        expected=colors[parity]
        if (np.max(abs(colors[0]-colors[1]))<18
                or (np.max(abs(bg-expected),axis=1)>26).sum()>6):
            return None
        reader=copy(self)
        reader.bg=expected
        return reader

    def read(self,a):
        rgb,masks,bgs=features(a,self.noise)
        if (np.max(abs(bgs-self.bg),axis=1)>42).sum()>6:
            return '.'*64,list(range(64))
        out=[]
        errors=[]
        for i,m in enumerate(masks):
            texture=(self.noise>=25 and np.max(abs(bgs[i]-self.bg[i]))<=16
                     and m.mean()<.045 and (m>.8).mean()<.006)
            if m.mean()<.025 or texture:
                out.append('.')
                if np.max(abs(bgs[i]-self.bg[i]))>38 and m.mean()>.01:
                    errors.append(i)
                continue
            scores=self.dist(rgb[i],m)
            # A checked king on Lichess has a red radial glow. Accept a
            # masked match only if it identifies a king with a clear margin.
            if scores.min()>.29 and np.mean(rgb[i,:,0]-rgb[i,:,1]>80)>.065:
                clean=m.copy()
                clean[rgb[i,:,0]-rgb[i,:,1]>48]=0
                alt=self.dist(rgb[i],clean)
                if self.labels[self.ids[alt.argmin()]] in 'Kk' and alt.min()<.25:
                    scores=alt
            if .29<scores.min()<.57 and m.mean()>.07:
                scores=self.refine(a[i],scores)
            j=scores.argmin()
            p=self.labels[self.ids[j]]
            other=scores[self.labels[self.ids]!=p].min()
            if scores[j]>.31 or other-scores[j]<.052 or m.mean()<.07:
                shape=contour_scores(self.edges[self.ids],contours(a[i:i+1],self.noise)[0])
                best=shape.argmin()
                label=self.labels[self.ids[best]]
                margin=shape[self.labels[self.ids]!=label].min()-shape[best]
                if m.mean()>.07 and shape[best]<.27 and margin>.105 and scores[best]<.82:
                    p=label
                else:
                    # Identical white/black silhouettes (e.g. outline sets): require strong colour margin too.
                    same_col=np.array([k.isupper()==p.isupper() for k in self.labels[self.ids]])
                    opp_col=~same_col
                    cbest=int(np.flatnonzero(same_col)[shape[same_col].argmin()])
                    clabel=self.labels[self.ids[cbest]]
                    rivals=same_col&(self.labels[self.ids]!=clabel)
                    if (m.mean()>.07 and opp_col.any() and rivals.any()
                            and shape[cbest]<.27 and shape[rivals].min()-shape[cbest]>.105
                            and scores[cbest]<.72 and scores[opp_col].min()-scores[cbest]>.14):
                        p=clabel
                    else:
                        errors.append(i)
            out.append(p)
        return ''.join(out),errors


