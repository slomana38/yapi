"""Local template library. Only store board squares, never window screenshots."""
import numpy as np
from functools import lru_cache
from tani import Reader,features,contours
from konum import PIECES,START,Position

def occupancy(a):
    # Estimate texture from the quietest half of the squares.
    rgb,_,bg=features(a)
    tails=np.percentile(np.max(abs(rgb-bg[:,None,:]),axis=2),99,axis=1)
    noise=float(np.clip(np.percentile(tails,41)+2,10,38))
    m=features(a,noise)[1]
    mask=m.mean(1)
    if noise>=25:
        # Match Reader.read's wood/marble grain tolerance on empty squares.
        mask=np.where((mask<.045)&((m>.8).mean(1)<.006),0.0,mask)
    return mask,noise

def rebuild(a,labels,noise):
    reader=Reader.__new__(Reader)
    reader.reference=a
    reader.edges=contours(a,noise)
    reader.labels=np.array(list(labels))
    reader.noise=noise
    reader.rgb,reader.mask,reader.bg=features(a,noise)
    reader.ids=np.flatnonzero(~np.isin(reader.labels,['.','?']))
    return reader.recolor(a)

def adapt(a,board):
    """Learn a changed set only from unchanged occupancy and coherent colours."""
    amounts,noise=occupancy(a)
    taken=np.array([p!='.' for p in board])
    if (amounts[taken]<.08).any() or (amounts[~taken]>.032).any():
        return None
    from siniflandir import royal_check
    if not royal_check(a,board,noise):
        return None
    reader=rebuild(a,board,noise)
    if reader is None:
        return None
    light,dark,w_dark,b_light=[],[],[],[]
    sq_bright=reader.bg.mean(1)
    is_light_sq=(np.arange(64)//8+np.arange(64)%8)%2==(0 if sq_bright[0]>=sq_bright[1] else 1)
    for i in reader.ids:
        mask=reader.mask[i]
        value=reader.rgb[i][mask>.65].mean()
        if not np.isfinite(value):
            return None
        if board[i].isupper():
            light.append(value)
            if not is_light_sq[i]:
                w_dark.append(value)
        else:
            dark.append(value)
            if is_light_sq[i]:
                b_light.append(value)
        scores=reader.dist(reader.rgb[i],mask)
        same=(reader.labels[reader.ids]==board[i])&(reader.ids!=i)
        other=reader.labels[reader.ids]!=board[i]
        if same.any() and (scores[same].min()>.36 or scores[same].min()+.05>scores[other].min()):
            if not reader.repeated_shape(i):
                return None
    if not light or not dark:
        return None
    if w_dark and b_light:
        if min(w_dark)-max(b_light)<12 or np.median(light)-np.median(dark)<8:
            return None
    elif min(light)-max(dark)<12:
        return None
    result,errors=reader.read(a)
    if errors or result!=board:
        return None
    return reader

@lru_cache(maxsize=1)
def openings():
    # Include an initial move by each side. Never infer a position from a
    # non-unique occupied-square pattern.
    result={}
    def record(pos):
        key=bytes(p!='.' for p in pos.board)
        result[key]=pos.board if key not in result else None
    start=Position()
    record(start)
    for _,white in start.moves():
        record(white)
        for _,black in white.moves():
            record(black)
    return result

def first_move(a,automatic):
    """Check legal opening layouts, both orientations and repeated piece shapes."""
    strength,_=occupancy(a)
    if (strength>.08).sum()!=32 or ((strength>=.032)&(strength<=.08)).any():
        return None
    candidates=[]
    for flip in ([False,True] if automatic else [False]):
        observed=(strength[::-1] if flip else strength)>.08
        board=openings().get(observed.tobytes())
        if board:
            reader=adapt(a[::-1] if flip else a,board)
            if reader:
                candidates.append((reader,flip))
    return candidates[0] if len(candidates)==1 else None

def save_library(path,readers):
    tmp=path.with_suffix('.tmp')
    with tmp.open('wb') as f:
        np.savez(f,frames=np.array([r.reference for r in readers],dtype='f'),
                 labels=np.array([r.labels for r in readers]),noise=np.array([r.noise for r in readers]))
    tmp.replace(path)

def load_library(path):
    with np.load(path,allow_pickle=False) as data:
        frames,labels,noise=data['frames'],data['labels'],data['noise']
    readers=[]
    for a,row,n in zip(frames,labels,noise):
        if a.shape!=(64,48,48,3) or len(row)!=64 or not set(row)<=set(PIECES+'.?'):
            continue
        r=rebuild(a,row,float(n))
        if r is not None and len(set(row)&set(PIECES))>=2:
            readers.append(r)
    return readers

class Corrections:
    def __init__(self,path):
        self.path=path
        self.items=[]
        if path.exists():
            try:
                with np.load(path,allow_pickle=False) as data:
                    self.items=[(tile,str(p)) for tile,p in zip(data['tiles'],data['pieces'])
                                if tile.shape==(48,48,3) and str(p) in PIECES+'.']
            except (ValueError,OSError,KeyError):
                pass

    def save(self,items):
        tmp=self.path.with_suffix('.tmp')
        with tmp.open('wb') as f:
            np.savez(f,tiles=np.array([t for t,p in items],dtype='f'),
                     pieces=np.array([p for t,p in items]))
        tmp.replace(self.path)
        self.items=items

    def apply(self,frame,board,errors):
        if not self.items:
            return board,errors
        out=list(board)
        errors=set(errors)
        for tile,p in self.items:
            # Match the actual pixels, not a square address or game.
            delta=np.abs(frame[:,::3,::3]-tile[::3,::3]).mean((1,2,3))
            for i in np.flatnonzero(delta<2):
                if np.abs(frame[i]-tile).mean()<2:
                    out[i]=p
                    errors.discard(int(i))
        return ''.join(out),sorted(errors)

