"""Run with a local board screenshot as argv[1]. No profile changes."""
import os,sys,runpy,tempfile,tkinter as tk
from pathlib import Path
import numpy as np
from PIL import Image
from alan import boards
from tani import squares,Reader
from hafiza import first_move,load_library
from konum import Position

def check(image):
    box=boards(image)[0]
    frame=squares(image.crop(box),False)
    pos=dict(dict(Position().moves())['e2e4'].moves())['c7c5']
    for flip in (False,True):
        reader,found=first_move(frame[::-1] if flip else frame,True)
        assert found==flip and reader.read(frame)==(pos.board,[])
    print('Grid, both orientations and 64 squares OK',box)
    altered=frame.copy()
    altered[56]=frame[57]
    assert not first_move(altered,True)
    print('Conflicting rook and knight rejected')
    with tempfile.TemporaryDirectory() as d:
        os.environ['YAPI_EXE_DATA']=d
        root=tk.Tk()
        root.withdraw()
        app=runpy.run_path('ekran.pyw')['App'](root)
        try:
            original=Path(os.environ['LOCALAPPDATA'])/'Yapi'/'profil'/'sablon.npy'
            if original.exists():
                app.readers=[Reader(a) for a in np.load(original,allow_pickle=False).reshape(-1,64,48,48,3)]
                app.reader=app.readers[0]
            app.box=list(box)
            app.automatic=False
            app.capture=lambda:frame
            jobs=[]
            class Sink:
                import queue
                results=queue.Queue()
                def submit(self,job):
                    jobs.append(job)
                def close(self):
                    pass
            app.engine=Sink()
            for _ in range(6):
                app.scan()
            assert not app.errors and app.pos==pos and app.history==['e2e4','c7c5'],app.status['text']
            assert len(jobs)==1 and jobs[0][-1] is True
            assert load_library(app.library)[0].read(frame)==(pos.board,[])
            print('Manual white orientation, history, turn, castling, EP and profile reload OK')
        finally:
            app.exit()

if __name__=='__main__':
    with Image.open(sys.argv[1]) as source:
        check(source.convert('RGB'))

