import unittest
import numpy as np
from tani import Reader, squares
from konum import START
from test_ekran import render


class TextureTest(unittest.TestCase):
    def test_textured_empty_and_foreign_shape(self):
        a=squares(render(START,size=84),False).copy()
        y,x=np.mgrid[:48,:48]
        for i,tile in enumerate(a):
            dark=(i%8+i//8)%2
            base=np.array([128,90,54] if dark else [200,166,113])
            texture=20*np.sin(.9*x+.07*y+i)+9*np.sin(1.6*x-.15*y+i)
            original=np.array([118,150,86] if dark else [238,238,210])
            empty=np.max(abs(tile-original),axis=2)<12
            tile[empty]=(base+texture[:,:,None])[empty]
        reader=Reader(a)
        self.assertGreaterEqual(reader.noise,25)
        sample=a.copy()
        sample[16]=reader.bg[16]
        sample[16,15:25,16:25]+=49
        board,errors=reader.read(sample)
        self.assertEqual(board[16],'.')
        self.assertNotIn(16,errors)
        sample[16,14:30,14:30]=0
        _,errors=reader.read(sample)
        self.assertIn(16,errors)


if __name__=='__main__':
    unittest.main()
