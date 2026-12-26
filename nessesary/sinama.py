"""Regression checks for focus, recognition, local memory and UI. Never uses the network."""
from deneme import *
from hafiza import adapt,load_library,save_library,Corrections
from tani import Reader,squares
from izleme import continuation,direction
from unittest.mock import patch
from ctypes import wintypes as w
from arayuz import GLYPH
from tkinter import ttk

def restore():
    u.CreateWindowExW.restype=w.HWND
    h=u.CreateWindowExW(0,'STATIC','Yapı test',0xcf0000,370,80,500,550,0,0,0,0)
    try:
        u.ShowWindow(h,4)
        t=Target((400,180,800,580),h)
        u.ShowWindow(h,6)
        time.sleep(.2)
        before=u.GetForegroundWindow()
        assert u.IsIconic(h)
        assert t.read() is None
        time.sleep(.25)
        assert not u.IsIconic(h) and before==u.GetForegroundWindow() and before!=h
        print('Native restore behind foreground OK')
    finally:
        u.DestroyWindow(h)

def rules():
    pos=Position()
    for move in 'e2e4 a7a6 e4e5 d7d5 e5d6 e7d6 g1f3 g8f6 f1e2 b8c6 e1g1'.split():
        q=dict(pos.moves())[move]
        assert continuation(pos,q.board)==((move,q),)
        assert direction(q.board[::-1],pos) is True
        pos=q
    assert 'K' not in pos.rights and 'Q' not in pos.rights
    print('En passant, castling, orientation OK')

def verify(folder):
    os.environ['YAPI_EXE_DATA']=str(folder)
    frames=samples()
    for a in frames:
        f=squares(picture(a,512),False)
        reader=Reader(f)
        moved=f.copy()
        moved[36],moved[52]=f[52],f[20]
        board=dict(Position().moves())['e2e4'].board
        from hafiza import first_move
        assert first_move(moved[::-1],True)[1] is True
        assert first_move(moved,True)[1] is False
        assert adapt(moved,board)
        assert adapt(f,board) is None
        assert reader.read(f)==(START,[])
        save_library(folder/'check.npz',[reader])
        assert load_library(folder/'check.npz')[0].read(f)==(START,[])
        print('Opening, template transfer, persistence OK')
    from tani import EDGE
    from alan import locate
    tinted=frames[0].copy()
    for i,tile in enumerate(tinted):
        bg=np.median(tile[EDGE],axis=0)
        tile[np.max(abs(tile-bg),axis=2)<18]=([60,160,150],[192,90,164])[(i//8+i)%2]
    im=picture(tinted,512)
    assert boards(im) and locate(im,(200,200),(200,200))
    print('Equal luminance OK')
    root=tk.Tk()
    root.withdraw()
    app=runpy.run_path('ekran.pyw')['App'](root)
    def descendants(win):
        for widget in win.winfo_children():
            yield widget
            yield from descendants(widget)
    try:
        app.store_templates(reader,False)
        app.engine=object()
        app.frame=f
        app.errors=[0]
        app.correct()
        button=next(b for b in descendants(root) if isinstance(b,tk.Button) and b['text']==GLYPH['r'] and b['fg']=='black')
        button.invoke()
        app.engine=None
        fixed=Corrections(folder/'duzeltmeler.npz')
        wrong='b'+START[1:]
        assert fixed.apply(f,wrong,[0])==(START,[])
        app.memory()
        win=[v for v in root.winfo_children() if isinstance(v,tk.Toplevel)][-1]
        with patch('tkinter.messagebox.askyesno',return_value=True):
            next(v for v in descendants(win) if isinstance(v,tk.Button)).invoke()
            assert not Corrections(folder/'duzeltmeler.npz').items
            combo=next(v for v in descendants(win) if isinstance(v,ttk.Combobox))
            combo.current(1)
            combo.event_generate('<<ComboboxSelected>>')
            root.update()
            next(v for v in descendants(win) if isinstance(v,tk.Button)).invoke()
            assert len(load_library(app.library)[0].ids)==31
        print('Single-click correction, reopen, individual deletion OK')
    finally:
        app.engine=None
        app.exit()

if __name__=='__main__':
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    restore()
    rules()
    with tempfile.TemporaryDirectory() as folder:
        verify(Path(folder))

