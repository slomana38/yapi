import unittest
from PIL import Image, ImageDraw, ImageFont
import time
import numpy as np
import runpy
import tkinter as tk
from konum import *
from tani import Reader,squares
from motor import Engine,DEFAULT

ui=runpy.run_path('ekran.pyw')


def render(board,reverse=False,size=77,lit=(),unknown=None):
    im=Image.new('RGB',(size*8,)*2)
    draw=ImageDraw.Draw(im)
    font=ImageFont.truetype('seguisym.ttf',int(size*.83))
    for i,p in enumerate(board):
        j=63-i if reverse else i
        x,y=j%8*size,j//8*size
        dark=(j%8+j//8)%2
        bg=(['#f6f669','#baca44'] if i in lit else ['#eeeed2','#769656'])[dark]
        draw.rectangle((x,y,x+size-1,y+size-1),bg)
        if p!='.':
            glyph=ui['GLYPH'][p]
            a,b,c,d=font.getbbox(glyph)
            draw.text((x+(size-c-a)//2,y+(size-b-d)//2),glyph,font=font,
                      fill='#fcfcfc' if p.isupper() else '#222222',stroke_width=1,stroke_fill='#171717')
        if j%8==0:
            draw.text((x+1,y),name(i)[1],fill='#557744')
        if i==unknown:
            draw.rectangle((x+10,y+8,x+size-9,y+size-7),'#bd4567')
    return im


class Test(unittest.TestCase):
    def test_perft(self):
        def count(p,n):
            return sum(count(q,n-1) for m,q in p.moves()) if n else 1
        self.assertEqual(count(Position(),3),8902)
        p=Position.parse('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1')
        self.assertEqual(count(p,2),2039)

    def test_rules(self):
        for line in ['e2e4 a7a6 e4e5 d7d5 e5d6','e2e4 e7e5 g1f3 b8c6 f1c4 g8f6 e1g1']:
            p=Position()
            for m in line.split():
                p=dict(p.moves())[m]
                self.assertEqual(Position.parse(p.fen()),p)
            if m=='e5d6':
                self.assertEqual(p.board[index('d5')],'.')
            else:
                self.assertEqual(p.rights,'kq')
                self.assertEqual(p.board[index('f1')],'R')
        p=Position.parse('4k3/P7/8/8/8/8/8/4K3 w - - 0 1')
        self.assertEqual(dict(p.moves())['a7a8n'].board[0],'N')
        for s in ['8/8/8/8/8/8/8/8 w - - 0 1','4k3/8/8/8/8/8/8/4K3 w K - 0 1','4k3/8/8/8/8/8/8/4K3 w - d6 0 1']:
            with self.assertRaises(ValueError):
                Position.parse(s)

    def test_wood(self):
        # A structured grain with a different phase on each square.
        def grain(board):
            a=squares(render(board,size=84),False)
            y,x=np.mgrid[:48,:48]
            for i,tile in enumerate(a):
                dark=(i%8+i//8)%2
                base=np.array([128,90,54] if dark else [200,166,113])
                texture=(20*np.sin(.9*x+.07*y+i)+9*np.sin(1.6*x-.15*y+i))
                original=np.array([118,150,86] if dark else [238,238,210])
                mask=np.max(abs(tile-original),axis=2)<12
                tile[mask]=(base+texture[:,:,None])[mask]
            return a
        reader=Reader(grain(START))
        self.assertGreater(reader.noise,20)
        q=dict(Position().moves())['e2e4']
        self.assertEqual(reader.read(grain(q.board)),(q.board,[]))

    def test_reversed_calibration(self):
        with self.assertRaises(ValueError):
            Reader(squares(render(START,True),False))

    def test_read(self):
        for rev in [False,True]:
            reader=Reader(squares(render(START,rev),rev))
            p=Position()
            for move in 'e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4'.split():
                p=dict(p.moves())[move]
                lit=[index(move[:2]),index(move[2:])]
                board,errors=reader.read(squares(render(p.board,rev,lit=lit),rev))
                self.assertEqual(errors,[],(rev,move,[name(i) for i in errors]))
                self.assertEqual(board,p.board)
            self.assertIn(19,reader.read(squares(render(p.board,rev,unknown=19),rev))[1])

    @unittest.skipUnless(DEFAULT.exists(),'Yerel motor gerekli')
    def test_live(self):
        root=tk.Tk()
        root.withdraw()
        app=ui['App'](root)
        try:
            app.rev.set(False)
            app.box=[0,0,616,616]
            app.reader=Reader(squares(render(START),False))
            app.path=str(DEFAULT)
            app.capture=lambda:squares(render(START),False)
            app.start()
            def wait_result():
                end=time.monotonic()+14
                while time.monotonic()<end:
                    app.scan()
                    if '→' in app.best.cget('text'):
                        return
                    time.sleep(.12)
                self.fail(app.status.cget('text'))
            wait_result()
            app.capture=lambda:squares(render(START,unknown=5),False)
            app.scan()
            self.assertNotIn('→',app.best.cget('text'))
            p=dict(Position().moves())['e2e4']
            app.capture=lambda:squares(render(p.board,lit=[36,52]),False)
            wait_result()
            self.assertEqual(app.pos,p)
            self.assertFalse(app.pos.white)
            q=dict(dict(p.moves())['c7c5'].moves())['g1f3']
            app.capture=lambda:squares(render(q.board),False)
            app.scan()
            app.scan()
            self.assertNotIn('→',app.best.cget('text'))
            self.assertEqual(app.pos,q)
            self.assertEqual(app.history,['e2e4','c7c5','g1f3'])
            wait_result()
            app.capture=lambda:app.lost('Pencere kapalı')
            app.scan()
            self.assertTrue(app.paused)
            self.assertEqual(app.pos,q)
            self.assertNotIn('→',app.best.cget('text'))
            app.capture=lambda:squares(render(q.board,True),app.rev.get())
            wait_result()
            self.assertTrue(app.rev.get())
            self.assertFalse(app.paused)
            self.assertEqual(app.pos,q)
            # A new position beyond the automatic two-ply opening path needs confirmation.
            fresh=Position()
            for move in ('d2d4','d7d5','c2c4'):
                fresh=dict(fresh.moves())[move]
            app.capture=lambda:squares(render(fresh.board,True),app.rev.get())
            app.scan()
            app.scan()
            self.assertIsNotNone(app.question)
            self.assertNotIn('→',app.best['text'])
            self.assertNotIn('FEN',app.status['text'])
            for var in app.quick_rights.values():
                var.set(True)
            app.answer(False)
            self.assertEqual(app.pos.rights,'KQkq')
            self.assertFalse(app.pos.white)
            self.assertIsNone(app.question)
            wait_result()
            engine=app.engine
            app.stop()
            self.assertIsNotNone(engine.proc.poll())
        finally:
            app.exit()


if __name__=='__main__':
    unittest.main(verbosity=2)

