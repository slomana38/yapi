from dataclasses import dataclass

FILES = 'abcdefgh'
START = 'rnbqkbnrpppppppp' + '.' * 32 + 'PPPPPPPPRNBQKBNR'
PIECES = 'KQRBNPkqrbnp'
CASTLES = {'K': (60,63), 'Q': (60,56), 'k': (4,7), 'q': (4,0)}
DIAG = [(1,1),(1,-1),(-1,1),(-1,-1)]
ORTH = [(1,0),(-1,0),(0,1),(0,-1)]
KNIGHT = [(a,b) for a in (-2,-1,1,2) for b in (-2,-1,1,2) if abs(a)!=abs(b)]


def name(i):
    return FILES[i%8] + str(8-i//8)


def index(s):
    if len(s)!=2 or s[0] not in FILES or s[1] not in '12345678':
        raise ValueError('Geçersiz kare adı.')
    return FILES.index(s[0])+8*(8-int(s[1]))


def rays(i, dirs, limit=7):
    for x,y in dirs:
        a,b=i%8,i//8
        for _ in range(limit):
            a,b=a+x,b+y
            if not (0<=a<8 and 0<=b<8):
                break
            yield b*8+a, (x,y)


def attacked(board,i,white):
    for dirs,kinds,limit in [(KNIGHT,'N',1),(ORTH,'RQ',7),(DIAG,'BQ',7)]:
        blocked=set()
        for j,d in rays(i,dirs,limit):
            if d in blocked or board[j]=='.':
                continue
            blocked.add(d)
            p=board[j]
            if p.isupper()!=white:
                continue
            if p.upper() in kinds:
                return True
            if limit==7 and abs(j-i)<=9:
                if p.upper()=='K' or (p.upper()=='P' and dirs==DIAG and d[1]==(1 if white else -1)):
                    return True
    return False


@dataclass(frozen=True)
class Position:
    board: str = START
    white: bool = True
    rights: str = 'KQkq'
    ep: int = -1
    half: int = 0
    full: int = 1

    def check(self, white):
        return attacked(self.board,self.board.index('K' if white else 'k'),not white)

    def validate(self):
        b=self.board
        if len(b)!=64 or set(b)-set(PIECES+'.') or b.count('k')!=1 or b.count('K')!=1:
            raise ValueError('Her renkten bir şah olmalı. Taşları kontrol edin.')
        if set(b[:8]+b[-8:]) & set('pP'):
            raise ValueError('İlk veya son yatayda piyon olamaz.')
        for side in ('PNBRQK','pnbrqk'):
            n,a,c,f,v,k=[b.count(p) for p in side]
            if n+a+c+f+v+k>16 or n+max(0,a-2)+max(0,c-2)+max(0,f-2)+max(0,v-1)>8:
                raise ValueError('Taş sayıları geçersiz.')
        if self.check(not self.white):
            raise ValueError('Sırası olmayan taraf şahta. Sırayı ve taşları düzeltin.')
        if set(self.rights)-set(CASTLES) or len(set(self.rights))!=len(self.rights):
            raise ValueError('Rok hakları KQkq veya - olmalı.')
        for r in self.rights:
            i,j=CASTLES[r]
            if b[i]+b[j]!=('KR' if r.isupper() else 'kr'):
                raise ValueError('Rok hakkı şah ve kale konumuyla uyuşmuyor.')
        if not 0<=self.half<=10000 or not 1<=self.full<=100000:
            raise ValueError('Hamle sayaçlarını kontrol edin.')
        if self.ep!=-1:
            t=self.ep
            d=8 if self.white else -8
            if (t//8!=(2 if self.white else 5) or b[t]!='.' or b[t-d]!='.'
                    or b[t+d]!=('p' if self.white else 'P') or self.half):
                raise ValueError('Geçerken alma hedefi veya yarım hamle sayacı hatalı.')
        return self

    def fen(self):
        rows=[]
        for i in range(0,64,8):
            s=self.board[i:i+8]
            for n in range(8,0,-1):
                s=s.replace('.'*n,str(n))
            rows.append(s)
        return ' '.join(['/'.join(rows),'w' if self.white else 'b',self.rights or '-',
                         name(self.ep) if self.ep!=-1 else '-',str(self.half),str(self.full)])

    @classmethod
    def parse(cls,s):
        parts=s.split()
        if len(parts)!=6 or parts[1] not in ('w','b'):
            raise ValueError('FEN altı alan içermeli. Sıra w veya b olmalı.')
        rows=[''.join('.'*int(c) if c in '12345678' else c for c in r) for r in parts[0].split('/')]
        if len(rows)!=8 or any(len(r)!=8 for r in rows) or not all(x.isascii() and x.isdigit() for x in parts[4:]):
            raise ValueError('FEN satırlarını ve sayaçlarını kontrol edin.')
        return cls(''.join(rows),parts[1]=='w','' if parts[2]=='-' else parts[2],
                   -1 if parts[3]=='-' else index(parts[3]),int(parts[4]),int(parts[5])).validate()

    def targets(self,i,p):
        b,w=self.board,self.white
        if p=='P':
            d=-8 if w else 8
            if b[i+d]=='.':
                yield i+d
                if i//8==(6 if w else 1) and b[i+2*d]=='.':
                    yield i+2*d
            for j,_ in rays(i,[(-1,d//8),(1,d//8)],1):
                if j==self.ep or (b[j]!='.' and b[j].isupper()!=w):
                    yield j
            return
        dirs={'K':DIAG+ORTH,'Q':DIAG+ORTH,'R':ORTH,'B':DIAG,'N':KNIGHT}[p]
        blocked=set()
        for j,d in rays(i,dirs,1 if p in 'KN' else 7):
            if d in blocked:
                continue
            if b[j]!='.':
                blocked.add(d)
                if b[j].isupper()==w:
                    continue
            yield j
        if p=='K' and not self.check(w):
            for r in self.rights:
                king,rook=CASTLES[r]
                step=1 if rook>i else -1
                if king==i and all(b[t]=='.' for t in range(i+step,rook,step)) and not attacked(b,i+step,not w):
                    yield i+2*step

    def moves(self):
        for i,c in enumerate(self.board):
            if c=='.' or c.isupper()!=self.white:
                continue
            p=c.upper()
            for j in self.targets(i,p):
                b=list(self.board)
                if p=='P' and j==self.ep:
                    b[i//8*8+j%8]='.'
                if p=='K' and abs(i-j)==2:
                    rook=i+3 if j>i else i-4
                    b[(i+j)//2],b[rook]=b[rook],'.'
                b[i]='.'
                rights=''.join(r for r in self.rights if i not in CASTLES[r] and j not in CASTLES[r])
                ep=(i+j)//2 if p=='P' and abs(i-j)==16 else -1
                half=0 if p=='P' or b[j]!='.' else self.half+1
                for promotion in ('qrbn' if p=='P' and j//8 in (0,7) else ['']):
                    b[j]=(promotion.upper() if self.white else promotion) if promotion else c
                    pos=Position(''.join(b),not self.white,rights,ep,half,self.full+int(not self.white))
                    if not pos.check(self.white):
                        yield name(i)+name(j)+promotion,pos

