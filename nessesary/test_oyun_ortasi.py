import queue
import unittest
import tkinter as tk
from unittest.mock import Mock
from test_ekran import ui,render
from izleme import last_move,possible_ep,possible_rights,valid_turns
from konum import Position,index,START
from tani import squares,Reader


# Reproduce the observed piece placement without storing a screen capture.
BOARD='r.b..rk.pp...ppp..p..n....b...q...Bp.....P....P.PBPPNP.PR..Q.RK.'
LIT=(index('g3'),index('g2'))


class Midgame(unittest.TestCase):
    def test_highlight_rules(self):
        self.assertEqual(last_move(BOARD,LIT),(False,-1))
        self.assertIsNone(last_move(BOARD,(index('a4'),index('g3'))))
        self.assertEqual(possible_rights(BOARD),'')
        self.assertEqual(valid_turns(BOARD),(True,False))
        self.assertEqual(valid_turns('.'*64),())
        p=Position()
        for m in 'e2e4 a7a6 e4e5 d7d5'.split():
            p=dict(p.moves())[m]
        self.assertEqual(last_move(p.board,(index('d7'),index('d5'))),(True,index('d6')))
        self.assertEqual(possible_ep(p.board,True),(index('d6'),))
        self.assertEqual(possible_rights(p.board),'KQkq')
        p=Position()
        for m in 'e2e4 e7e5 g1f3 b8c6 f1c4 g8f6 e1g1'.split():
            p=dict(p.moves())[m]
        self.assertEqual(last_move(p.board,(index('e1'),index('g1'))),(False,-1))
        self.assertEqual(possible_rights(p.board),'kq')

    def setUp(self):
        self.root=tk.Tk()
        self.root.withdraw()
        self.app=ui['App'](self.root)
        self.app.reader=Reader(squares(render(START),False))
        self.app.box=[0,0,616,616]
        self.app.engine=Mock(results=queue.Queue())
        self.app.rev.set(False)

    def tearDown(self):
        for item in self.root.tk.call('after','info'):
            self.root.after_cancel(item)
        self.app.exit()

    def feed(self,board,marks=(),rev=True):
        im=render(board,rev,lit=marks)
        a=self.app
        a.grab=lambda:squares(im,a.rev.get())
        a.scan()
        a.scan()

    def test_black_midgame(self):
        a=self.app
        self.feed(BOARD,LIT)
        self.assertTrue(a.rev.get())
        self.assertIsNone(a.question)
        self.assertEqual(a.pos,Position(BOARD,False,''))
        self.assertTrue(a.recovered)
        a.engine.submit.assert_called_once()
        a.grab=Mock(side_effect=OSError('temporary'))
        a.scan()
        self.assertTrue(a.paused)
        self.feed(BOARD)
        self.assertFalse(a.paused)
        self.assertEqual(a.pos.board,BOARD)

    def test_no_highlights_follow_move(self):
        a=self.app
        self.feed(BOARD)
        self.assertIsNotNone(a.question)
        self.assertIsNone(a.pos)
        a.engine.submit.assert_not_called()
        p=dict(Position(BOARD,False,'').moves())['c8g4']
        self.feed(p.board)
        self.assertTrue(a.pos.white)
        self.assertEqual(a.pos.board,p.board)
        self.assertIsNone(a.question)

    def test_no_highlights_one_click(self):
        a=self.app
        self.feed(BOARD)
        self.assertIsNotNone(a.question)
        a.answer(False)
        self.feed(BOARD)
        self.assertFalse(a.pos.white)
        a.engine.submit.assert_called_once()

