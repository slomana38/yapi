"""Infer labels from legal positions, independently of a site's artwork."""
from functools import lru_cache
import numpy as np
from hafiza import adapt, occupancy
from konum import Position


def mask(board):
    return sum(1 << i for i,p in enumerate(board) if p!='.')


@lru_cache(maxsize=1)
def opening_pairs():
    return tuple((mask(q.board),q) for _,p in Position().moves() for _,q in p.moves())


def nearby(pos,goal,opening=False):
    """All matching layouts after zero, one or two legal plies, including captures."""
    if mask(pos.board)==goal:
        yield pos.board
    for _,first in pos.moves():
        occupied=mask(first.board)
        if occupied==goal:
            yield first.board
        # One move can empty two squares (castle or en passant).
        limit=1 if opening else 2
        if (occupied & ~goal).bit_count()>limit or (goal & ~occupied).bit_count()>limit:
            continue
        for _,second in first.moves():
            if mask(second.board)==goal:
                yield second.board


@lru_cache(maxsize=96)
def layouts(pos,goal):
    if pos is not None:
        if (goal^mask(pos.board)).bit_count()>8:
            return ()
        return tuple(set(nearby(pos,goal)))
    # New session: at most two moves per side. No castle is legal this early.
    if not 30<=goal.bit_count()<=32 or (goal^mask(Position().board)).bit_count()>8:
        return ()
    found=set()
    for occupied,first_pair in opening_pairs():
        if (occupied & ~goal).bit_count()<=2 and (goal & ~occupied).bit_count()<=2:
            found.update(nearby(first_pair,goal,True))
    return tuple(found)


def transfer(frame,position,automatic):
    """Accept only one visually consistent board across all candidate orientations."""
    strength,_=occupancy(frame)
    if ((strength>=.032)&(strength<.08)).any():
        return None
    matches=[]
    for flip in ((False,True) if automatic else (False,)):
        observed=strength[::-1] if flip else strength
        goal=sum(1<<int(i) for i in np.flatnonzero(observed>=.08))
        candidates=layouts(position,goal)
        # Ambiguous captures and promotions must not be silently resolved by
        # labelling an unfamiliar singleton with its own proposed identity.
        if len(candidates)>12:
            return None
        for board in candidates:
            reader=adapt(frame[::-1] if flip else frame,board)
            if reader is not None:
                matches.append((reader,flip))
                if len(matches)>1:
                    return None
    return matches[0] if matches else None

