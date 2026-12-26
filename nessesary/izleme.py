"""Conservative reconstruction of screen positions in a known game."""
from functools import lru_cache
from konum import Position, START, index


@lru_cache(maxsize=64)
def continuation(pos,board):
    if pos.board==board:
        return ()
    moves=list(pos.moves())
    for m,q in moves:
        if q.board==board:
            return ((m,q),)
    # A skipped pair is safe only when exactly one legal path fits.
    if sum(a!=b for a,b in zip(pos.board,board))>8:
        return None
    match=None
    for m,q in moves:
        src=index(m[:2])
        if board[src]==pos.board[src]:
            continue
        for n,r in q.moves():
            if r.board==board:
                if match is not None:
                    return None
                match=((m,q),(n,r))
    return match


def direction(board,pos):
    """True means the current orientation must be reversed, None means unknown."""
    if board.count('K')!=1 or board.count('k')!=1:
        return None
    for source in ([pos,Position()] if pos else [Position()]):
        matches=[flip for flip,candidate in ((False,board),(True,board[::-1]))
                 if continuation(source,candidate) is not None]
        if matches:
            return matches[0] if len(matches)==1 else None
    # A new game can already be beyond the two-ply search. Only use early-game
    # evidence when both kings and pawn majorities agree.
    matches=[]
    for flip,candidate in ((False,board),(True,board[::-1])):
        if (candidate.index('K')>=48 and candidate.index('k')<16
                and candidate[32:].count('P')>=4 and candidate[:32].count('p')>=4
                and candidate[32:].count('P')>candidate[:32].count('P')
                and candidate[:32].count('p')>candidate[32:].count('p')):
            matches.append(flip)
    return matches[0] if len(matches)==1 else None


def possible_rights(board):
    from konum import CASTLES
    return ''.join(r for r,(king,rook) in CASTLES.items()
                   if board[king]+board[rook]==('KR' if r.isupper() else 'kr'))


@lru_cache(maxsize=96)
def last_move(board,lit):
    """Verify both marked squares by constructing a legal preceding position."""
    if len(lit)!=2 or sum(board[i]=='.' for i in lit)!=1:
        return None
    src,dst=sorted(lit,key=lambda i:board[i]!='.')
    piece=board[dst]
    white=piece.isupper()
    try:
        Position(board,not white,'').validate()
    except ValueError:
        return None
    old=list(board)
    old[src]=piece
    rights=''
    if piece.upper()=='K' and abs(src-dst)==2:
        if src!=(60 if white else 4):
            return None
        rook=src+3 if dst>src else src-4
        mid=(src+dst)//2
        if old[rook]!='.' or old[mid]!=('R' if white else 'r'):
            return None
        old[rook],old[mid]=old[mid],'.'
        rights=('K' if dst>src else 'Q')
        if not white:
            rights=rights.lower()
    for taken in ('.' if rights else '.pnbrq'):
        old[dst]=taken if white else taken.upper()
        try:
            prior=Position(''.join(old),white,rights).validate()
        except ValueError:
            continue
        if dst not in prior.targets(src,piece.upper()):
            continue
        for move,result in prior.moves():
            if result.board==board and index(move[:2])==src and index(move[2:4])==dst:
                return result.white,result.ep
    return None


@lru_cache(maxsize=64)
def infer_transition(before,after):
    """A visible move can establish the turn even when highlights are off."""
    if before==after or not before:
        return None
    matches=set()
    for white in (True,False):
        try:
            prior=Position(before,white,possible_rights(before)).validate()
        except ValueError:
            continue
        for _,p in prior.moves():
            if p.board==after:
                matches.add((p.white,p.ep))
    return next(iter(matches)) if len(matches)==1 else None


@lru_cache(maxsize=96)
def valid_turns(board):
    allowed=[]
    for white in (True,False):
        try:
            Position(board,white,'').validate()
            allowed.append(white)
        except ValueError:
            pass
    return tuple(allowed)


def possible_ep(board,white):
    # Only prompt when an en-passant capture would actually be legal.
    if white not in valid_turns(board):
        return ()
    result=[]
    for t in range(16 if white else 40,24 if white else 48):
        try:
            p=Position(board,white,'',t).validate()
        except ValueError:
            continue
        if any(index(m[2:4])==t and board[index(m[:2])].upper()=='P'
               and index(m[:2])%8!=t%8 for m,_ in p.moves()):
            result.append(t)
    return tuple(result)
