"""Local integration checks using the bundled runtime, isolated profile and a real HWND."""
import os, ctypes, time, tempfile, runpy
import tkinter as tk
from pathlib import Path
from PIL import Image, ImageTk
import numpy as np
from alan import boards
from konum import START, Position
from pencere import Target, rect, owner, u

def picture(frame,n=512):
    a=frame.reshape(8,8,48,48,3).transpose(0,2,1,3,4).reshape(384,384,3)
    return Image.fromarray(a.astype('uint8')).resize((n,n))

def samples():
    source=Path(os.environ['LOCALAPPDATA'])/'Yapi'/'profil'/'sablon.npy'
    if source.exists():
        return np.load(source,allow_pickle=False).reshape(-1,64,48,48,3)
    from arayuz import piece_image
    def tile(i,p):
        im=Image.new('RGB',(48,48),'#e7d9c8' if (i+i//8)%2 else '#967353')
        if p!='.':
            piece=piece_image(p,48)
            im.paste(piece,(0,0),piece)
        return np.array(im,dtype='f')
    return np.array([[tile(i,p) for i,p in enumerate(START)]])

def check_window(a):
    root=tk.Tk()
    root.geometry('600x600+60+65')
    photo=ImageTk.PhotoImage(picture(a))
    canvas=tk.Label(root,image=photo,bd=0)
    canvas.place(x=30,y=31)
    root.update()
    x,y=canvas.winfo_rootx(),canvas.winfo_rooty()
    h=u.GetAncestor(root.winfo_id(),2)
    target=Target((x,y,x+512,y+512),h)
    try:
        print('rect',rect(h),target.local,flush=True)
        cover=tk.Toplevel(root)
        cover.geometry('620x630+50+50')
        cover.configure(bg='black')
        root.update()
        time.sleep(.15)
        result=target.read()
        from PIL import ImageGrab
        im=ImageGrab.grab(window=h)
        print('covered',bool(result),im.size,boards(im),flush=True)
        assert result and boards(result[0])
        root.geometry('600x600+110+100')
        root.update()
        assert target.read()[1][0]==x+50
    finally:
        target.closed=True
        root.destroy()

if __name__=='__main__':
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    frames=samples()
    for a in frames:
        im=Image.new('RGB',(1440,870),'#1d2333')
        im.paste(picture(a,456),(190,113))
        im.paste(picture(a,608),(750,141))
        start=time.monotonic()
        result=boards(im)
        assert len(result)==2 and all(max(abs(a-b) for a,b in zip(box,expected))<=2
                for box,expected in zip(result,[(750,141,1358,749),(190,113,646,569)])),result
        print(result,round(time.monotonic()-start,3),flush=True)
    check_window(frames[0])

