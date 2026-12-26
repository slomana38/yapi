"""Local, blank-profile tests. No user templates or screenshots required."""
import tempfile,os,runpy,queue
from pathlib import Path
import tkinter as tk
import numpy as np
from PIL import Image,ImageFont,ImageDraw
from konum import Position,START
from hafiza import first_move,load_library
from ogrenme import transfer
from tani import squares
from deneme import picture

def theme(board,style):
    backgrounds=[('#b58760','#efd9b2'),('#436778','#bee1cf'),('#525679','#f6d6e5'),('#6c7759','#e0dfb7')]
    colors=[('#24201f','#fff9f0'),('#0c2740','#ffe088'),('#321c45','#f6f3f1'),('#002d1a','#f6fbba')]
    glyphs='♚♛♜♝♞♟' if style<2 else '♔♕♖♗♘♙'
    font=ImageFont.truetype('seguisym.ttf',[84,74,81,78][style])
    tiles=[]
    for i,p in enumerate(board):
        tile=Image.new('RGB',(96,96),backgrounds[style][(i+i//8)%2])
        if p!='.':
            glyph=glyphs['KQRBNP'.index(p.upper())]
            draw=ImageDraw.Draw(tile)
            x,y,r,b=draw.textbbox((0,0),glyph,font=font)
            draw.text(((96-x-r)//2,(96-y-b)//2),glyph,font=font,fill=colors[style][p.isupper()],
                      stroke_width=[1,3,2,1][style],stroke_fill=colors[style][p.isupper()] if style>=2 else '#141218')
        tiles.append(np.array(tile.resize((48,48)),dtype='f'))
    return squares(picture(np.stack(tiles),680),False)

def moves(seq):
    p=Position()
    for move in seq.split():
        p=dict(p.moves())[move]
    return p

def check():
    start='e2e4 c7c5 g1f3 b8c6'
    mid=start+' d2d4 c5d4 f3d4 g8f6'
    for k in range(4):
        for seq in ['',start]:
            p=moves(seq)
            a=theme(p.board,k)
            for rev in (False,True):
                view=a[::-1] if rev else a
                result=first_move(view,True) or transfer(view,None,True)
                assert result and result[1]==rev and result[0].read(a)==(p.board,[]),(k,seq,rev)
        for suffix in ['',' b1c3',' b1c3 d7d6']:
            p=moves(mid+suffix)
            a=theme(p.board,k)
            result=transfer(a[::-1],moves(mid),True)
            assert result and result[1] and result[0].read(a)==(p.board,[]),(k,suffix)
        # Singletons moving onto the opposite square colour (Q->dark, K->light, O-O).
        r0=first_move(theme(START,k),True)[0]
        for seq in ['d2d4 e7e5 d1d2','e2e4 e7e5 e1e2','e2e4 e7e5 g1f3 b8c6 f1c4 g8f6 e1g1']:
            p=moves(seq)
            assert r0.read(theme(p.board,k))==(p.board,[]),(k,seq)
        # Conflicting piece swap must still be rejected.
        bad=theme(START,k).copy()
        bad[56]=bad[57]
        assert first_move(bad,True) is None and transfer(bad,None,True) is None,(k,'swap')
        print('Theme',k,'OK')
    return mid

class Sink:
    results=queue.Queue()
    def submit(self,job):
        self.job=job
    def close(self):
        pass

def integration(mid):
    with tempfile.TemporaryDirectory() as folder:
        os.environ['YAPI_EXE_DATA']=folder
        root=tk.Tk()
        root.withdraw()
        app=runpy.run_path('ekran.pyw')['App'](root)
        try:
            app.box=[0,0,680,680]
            app.engine=Sink()
            assert not app.readers
            def scan(pos,k,rev):
                a=theme(pos.board,k)
                app.capture=lambda:a[::-1] if rev!=app.rev.get() else a
                for _ in range(6):
                    app.scan()
                assert app.pos==pos and app.rev.get()==rev and not app.errors and app.active,(app.status['text'],app.errors,k)
            scan(Position(),0,False)
            seq=''
            for m in mid.split():
                seq=(seq+' '+m).strip()
                scan(moves(seq),0,False)
            for k,suffix,rev in [(1,'',False),(2,' b1c3',True),(3,' d7d6 f1e2',True)]:
                app.lost('Test')
                seq+=suffix
                scan(moves(seq),k,rev)
            assert app.history==seq.split()
            assert len(load_library(app.library))>=4
            # New game already 4 plies in on an unseen theme after a prior midgame.
            fresh=moves('e2e4 c7c5 g1f3 b8c6')
            alt=theme(fresh.board,3)
            # Keep only Theme 0 so Theme 3 is genuinely unseen when the new game starts.
            app.readers=app.readers[-1:]
            app.reader=app.readers[0]
            app.palette_reader=None
            app.lost('NewGame')
            app.capture=lambda:alt[::-1] if app.rev.get() else alt
            for _ in range(5):
                app.scan()
            assert not app.errors and app.preview==fresh.board and len(app.readers)==2,(app.status['text'],app.errors,len(app.readers))
            print('Blank profile, live changes, interruption, both directions and history OK')
        finally:
            app.exit()

if __name__=='__main__':
    integration(check())

