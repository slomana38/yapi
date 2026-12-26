import queue
import tempfile
import unittest
from pathlib import Path
import tkinter as tk
from unittest.mock import Mock
import numpy as np
from test_ekran import ui, render
from konum import START, Position
from tani import Reader, squares


def wood(a):
    # Same pieces on a Lichess-like brown board.
    a=a.copy()
    for i,tile in enumerate(a):
        dark=(i%8+i//8)%2
        original=np.array([118,150,86] if dark else [238,238,210])
        empty=np.max(abs(tile-original),axis=2)<12
        tile[empty]=[181,136,99] if dark else [240,217,181]
    return a


class Themes(unittest.TestCase):
    def setUp(self):
        self.root=tk.Tk()
        self.root.withdraw()
        self.app=ui['App'](self.root)
        g=ui['App'].store_templates.__globals__
        self.saved=g['REF'],g['CONFIG']
        self.tmp=tempfile.TemporaryDirectory()
        g['REF'],g['CONFIG']=Path(self.tmp.name)/'s.npy',Path(self.tmp.name)/'a.json'
        self.app.library=Path(self.tmp.name)/'taslar.npz'
        self.app.box=[0,0,616,616]
        self.app.engine=Mock(results=queue.Queue())
        self.app.rev.set(False)
        self.green=Reader(squares(render(START),False))
        self.app.readers=[self.green]
        self.app.reader=self.green

    def tearDown(self):
        for item in self.root.tk.call('after','info'):
            self.root.after_cancel(item)
        self.app.exit()
        g=ui['App'].store_templates.__globals__
        g['REF'],g['CONFIG']=self.saved
        self.tmp.cleanup()

    def feed(self,board):
        a=self.app
        a.capture=lambda:wood(squares(render(board,a.rev.get()),a.rev.get()))
        for _ in range(6):
            a.scan()

    def test_new_theme_calibrates_and_is_remembered(self):
        a=self.app
        self.feed(START)
        self.assertEqual(len(a.readers),2)
        self.assertIsNot(a.reader,self.green)
        self.assertEqual(a.pos,Position())
        self.assertEqual(np.load(a.library)['frames'].shape[0],2)
        # Back on the first theme mid-game: switch without a starting position.
        a.readers.reverse()
        a.reader=a.readers[0]
        self.assertIs(a.reader,self.green)
        p=dict(Position().moves())['e2e4']
        self.feed(p.board)
        self.assertIsNot(a.palette_reader or a.reader,self.green)
        self.assertEqual(a.pos.board,p.board)

    def test_new_palette_midgame_is_recognized(self):
        a=self.app
        p=dict(Position().moves())['e2e4']
        self.feed(p.board)
        self.assertFalse(a.paused)
        self.assertEqual(a.pos.board,p.board)
        self.assertIsNot(a.palette_reader or a.reader,self.green)

    def test_unknown_piece_set_midgame_warns(self):
        a=self.app
        p=dict(Position().moves())['e2e4']
        def obscured():
            frame=wood(squares(render(p.board,a.rev.get()),a.rev.get()))
            frame[16:40,5:43,5:43]=[180,30,180]
            return frame
        a.capture=obscured
        for _ in range(4):
            a.scan()
        self.assertFalse(a.active)
        self.assertTrue(a.errors or a.paused)
        a.engine.submit.assert_not_called()


if __name__=='__main__':
    unittest.main()
