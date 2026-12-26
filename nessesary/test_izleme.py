from pathlib import Path
from unittest.mock import patch
import tempfile
import tkinter as tk
import unittest
import numpy as np
from PIL import Image
from izleme import continuation, direction
from konum import Position, START
from tani import grid_box, squares, Reader
from test_ekran import ui,render


class Tracking(unittest.TestCase):
    def test_borders(self):
        for rev in (False,True):
            ref=Reader(squares(render(START),False))
            image=Image.new('RGB',(639,626),'#203222')
            image.paste(render(START,rev),(0,7))
            box=grid_box(image)
            self.assertEqual(box,(0,7,616,623))
            self.assertEqual(ref.read(squares(image.crop(box),rev)),(START,[]))
        self.assertIsNone(grid_box(Image.new('RGB',(600,600),'#202020')))

    def test_black_and_history(self):
        first=Position()
        second=dict(first.moves())['e2e4']
        third=dict(second.moves())['c7c5']
        self.assertTrue(direction(second.board[::-1],None))
        self.assertFalse(direction(third.board,first))
        self.assertTrue(direction(third.board[::-1],second))
        self.assertEqual(continuation(first,third.board),(('e2e4',second),('c7c5',third)))
        self.assertIsNone(continuation(first,dict(third.moves())['g1f3'].board))

    def test_no_template_and_cover(self):
        with tempfile.TemporaryDirectory(dir='.') as folder:
            config=Path(folder)/'cfg.json'
            reference=Path(folder)/'templates.npy'
            with patch.dict(ui['App'].__init__.__globals__,CONFIG=config,REF=reference,DATA=Path(folder)):
                root=tk.Tk()
                root.withdraw()
                app=ui['App'](root)
                try:
                    app.box=[0,0,616,616]
                    app.engine=type('Queue',(),{'submit':lambda self,job:None,
                                    'results':ui['queue'].Queue(),'close':lambda self:None})()
                    frame=render(START,True)
                    app.capture=lambda:squares(frame,app.rev.get()) if grid_box(frame) else app.lost('Örtülü')
                    for _ in range(3):
                        app.scan()
                    self.assertTrue(app.rev.get())
                    self.assertTrue(app.library.exists())
                    self.assertEqual(app.pos,Position())
                    frame=render(dict(Position().moves())['e2e4'].board,True)
                    app.scan()
                    app.scan()
                    self.assertFalse(app.pos.white)
                    confirmed=app.pos
                    for n in range(5):
                        frame=Image.new('RGB',(616,616),(n,n,n))
                        app.scan()
                        self.assertTrue(app.paused)
                        self.assertEqual(app.preview,confirmed.board)
                        self.assertEqual(app.pos,confirmed)
                        self.assertEqual(app.best['text'],'Tahta bekleniyor')
                    frame=render(confirmed.board,False)
                    app.scan()
                    app.scan()
                    self.assertFalse(app.paused)
                    self.assertFalse(app.rev.get())
                    self.assertEqual(app.pos,confirmed)
                    self.assertTrue(np.isfinite(np.load(app.library)['frames']).all())
                finally:
                    app.exit()


if __name__=='__main__':
    unittest.main()

