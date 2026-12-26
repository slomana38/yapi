"""Offline regression suite. Uses a clean profile, no screen access or engine."""
import os
import runpy
import tempfile
from pathlib import Path
import tkinter as tk
import numpy as np
from konum import START
from tema_test import theme,moves,Sink
from siniflandir import predict,royal_check
from hafiza import first_move,occupancy,load_library
from tani import squares
from deneme import picture

LINE='e2e4 c7c5 g1f3 b8c6 d2d4 c5d4 f3d4 g8f6'.split()
CASTLED='e2e4 e7e5 g1f3 b8c6 f1c4 g8f6 e1g1 f8c5 d2d3 e8g8'

def exercise(style,ply,reverse=False,warm=False):
    with tempfile.TemporaryDirectory() as folder:
        os.environ['YAPI_EXE_DATA']=folder
        root=tk.Tk()
        root.withdraw()
        app=runpy.run_path('ekran.pyw')['App'](root)
        app.engine=Sink()
        app.box=[0,0,680,680]
        try:
            assert not app.readers
            if warm:
                app.accept(moves(' '.join(LINE[:4])))
                app.store_templates(first_move(theme(START,(style+1)%4),True)[0],False)
                app.lost('Kesinti')
            p=moves(' '.join(LINE[:ply]))
            a=theme(p.board,style)
            if not ply:
                a[[59,60]]=a[[60,59]]
            app.capture=lambda:a[::-1] if reverse!=app.rev.get() else a
            for _ in range(6):
                app.scan()
            if not ply:
                assert not hasattr(app.engine,'job') and app.errors and not app.readers
                return
            assert app.preview==p.board and not app.errors and app.rev.get()==reverse
            assert app.question and not hasattr(app.engine,'job')
            assert load_library(app.library)[0].read(a)==(p.board,[])
            for key,var in app.quick_rights.items():
                var.set(key in p.rights)
            app.answer(p.white)
            for _ in range(3):
                app.scan()
            assert app.engine.job[-1]==p.white and app.pos.board==p.board
        finally:
            app.exit()

def main():
    for style in range(4):
        exercise(style,5)
        exercise(style,8,True)
        exercise(style,8,False,True)
        exercise(style,0)
        p=moves(CASTLED)
        a=theme(p.board,style)
        for v in (a,a[:,:,::-1],a*.75+25,
                  np.clip(a+np.random.default_rng(2).normal(0,4,a.shape),0,255).astype('f')):
            assert predict(v)==(p.board,[]),style
        # Both colours must pass independent crown checks. Never let reversed
        # crown labels validate themselves through their own learned templates.
        for pair in [[3,4],[59,60],[3,4,59,60]]:
            bad=theme(START,style)
            bad[pair]=bad[np.array(pair)^7]
            assert not royal_check(bad,START,occupancy(bad)[1])
        print('Style',style,'OK',flush=True)

    profile=Path(os.environ['LOCALAPPDATA'])/'Yapi'/'profil'/'taslar.npz'
    if profile.exists():
        for reader in load_library(profile):
            expected=''.join(reader.labels)
            if '?' in expected:
                continue
            for n in (456,780,1140):
                a=squares(picture(reader.reference,n),False)
                board,errors=predict(a)
                # Future unrelated styles may be outside the known domain.
                print('Local sample',n,'mismatches',sum(x!=y for x,y in zip(board,expected)),'uncertain',len(errors))

if __name__=='__main__':
    main()

