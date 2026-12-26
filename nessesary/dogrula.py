"""Exercise the shipped UI and engine against an independent Windows fixture."""
import os, sys, time, ctypes, tempfile, subprocess, runpy
from pathlib import Path
import tkinter as tk
from PIL import ImageTk
from deneme import picture,samples
from pencere import u,rect,Target,offset
from motor import Settings
from konum import Position,START
from hafiza import Corrections,load_library
from tani import Reader
import numpy as np

def fixture(folder):
    root=tk.Tk()
    root.geometry('640x620+75+90')
    root.title('Yapı • Yerel tahta testi')
    root.attributes('-topmost',True)
    label=tk.Label(root,bd=0)
    label.place(x=25,y=35)
    frames=samples()
    prev=None
    def change():
        nonlocal prev
        state=(folder/'step').read_text()
        if state and state!=prev:
            prev=state
            a=frames[int(state[0])%len(frames)].copy()
            if 'move' in state:
                a[36]=a[52]
                a[52]=a[20]
            if 'flip' in state:
                a=a[::-1]
            if 'blank' in state:
                a[:]=33
            label.im=ImageTk.PhotoImage(picture(a,512))
            label.config(image=label.im)
        root.after(75,change)
    change()
    root.update()
    (folder/'hwnd').write_text(str(u.GetAncestor(root.winfo_id(),2)))
    root.mainloop()

def run(folder):
    os.environ['YAPI_EXE_DATA']=str(folder)
    app_type=runpy.run_path('ekran.pyw')['App']
    root=tk.Tk()
    root.geometry('+930+50')
    app=app_type(root)
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args)
    def step(value):
        (folder/'step').write_text(value)
    def wait(predicate,timeout=12):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            root.update()
            if errors:
                raise errors[0][1]
            if predicate():
                return
            time.sleep(.025)
        raise AssertionError((app.status['text'],app.feed['text'],app.best['text'],app.errors,app.box,app.rev.get()))
    step('0')
    proc=subprocess.Popen([sys.executable,'-I','-B','-X','utf8',__file__,str(folder)])
    try:
        wait(lambda:(folder/'hwnd').exists())
        h=int((folder/'hwnd').read_text())
        x,y,*_=rect(h)
        # Keep other windows (including real chess games) outside this fixture.
        from pencere import render_client
        from alan import boards
        import takip
        def fixture_boards():
            with render_client(h) as image:
                return [Target(offset(b,x,y),h) for b in boards(image)]
        takip.discover=fixture_boards
        app.settings=Settings(mode='skill',skill=10,show_full=True,ms=150)
        app.start()
        wait(lambda:app.target and app.target.hwnd==h)
        wait(lambda:app.primary and app.comparison)
        assert app.pos.board==START and not app.rev.get()
        print('AUTO + DUAL',app.box,app.primary,app.comparison,flush=True)
        assert len(app.outlines)==4
        print('OUTLINE',len(app.outlines),'dimensions',root.winfo_width(),root.winfo_height(),flush=True)
        u.SetWindowPos(h,-2,0,0,0,0,0x13)
        u.ShowWindow(h,6)
        time.sleep(.25)
        before=u.GetForegroundWindow()
        wait(lambda:app.paused and app.target.restored,5)
        time.sleep(.25)
        print('UNSUPPORTED WINDOW PAUSED',before,u.GetForegroundWindow(),h,flush=True)
        assert before==u.GetForegroundWindow() and u.IsIconic(h)
        assert not app.primary and not app.comparison
        u.ShowWindow(h,4)
        wait(lambda:app.primary and app.comparison)
        step('0move')
        wait(lambda:app.pos and app.pos.board!=START and app.comparison)
        assert app.history==['e2e4'] and not app.pos.white
        print('MOVE',app.history,flush=True)
        step('1move')
        wait(lambda:len(app.readers)>1 or app.palette_reader is not None or len(samples())==1)
        wait(lambda:app.primary and app.comparison and not app.errors)
        assert app.history==['e2e4']
        print('THEME',len(app.readers),flush=True)
        step('1blank')
        wait(lambda:app.paused and not app.primary and not app.comparison)
        print('PAUSE',app.status['text'],flush=True)
        step('1flip')
        wait(lambda:app.rev.get() and app.pos.board==START and app.primary and app.comparison)
        assert app.history==[] and app.pos.white
        print('FLIP + NEW GAME',app.turn['text'],flush=True)
        extra=Target(app.box,h)
        app.targets.append(extra)
        app.cycle.config(state='normal')
        app.cycle.invoke()
        assert app.target is extra and not app.primary and not app.comparison
        print('SWITCH OK',flush=True)
        app.stop()
        assert not app.target and not app.pending and not app.engine
        assert all(w.state()=='withdrawn' for w in app.outlines)
        assert load_library(app.library)
        app.memory()
        root.update()
        assert not errors,errors
        print('MEMORY + STOP OK',flush=True)
    finally:
        app.exit()
        proc.terminate()
        proc.wait(timeout=5)

if __name__=='__main__':
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    if len(sys.argv)>1:
        fixture(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as d:
            run(Path(d))

