"""Window tracking controls and native correction dialogs."""
import tkinter as tk
from tkinter import ttk,messagebox
from time import monotonic,strftime
import os
import numpy as np
from PIL import Image,ImageTk
from pencere import Snapshot,discover,Target,owner,u
from hafiza import occupancy,save_library,Corrections
from arayuz import BG,PANEL,INK,ACCENT,DIM,WARN,GLYPH
from konum import START,PIECES,name
from tani import squares

def photo(parent,a,n):
    return ImageTk.PhotoImage(Image.fromarray(a.astype('uint8')).resize((n,n)),master=parent)

class Tracking:
    def init_tracking(self,data):
        self.library=data/'taslar.npz'
        self.corrections=Corrections(data/'duzeltmeler.npz')
        self.targets=[]
        self.target=self.pending=self.chosen=None
        self.outlines=[]
        self.last_photo=None
        self.retry=0
        self.stamp=''

    def controls(self,row):
        bar=row(48,6,PANEL)
        self.thumb=tk.Label(bar,bg=PANEL,bd=0)
        self.thumb.place(x=0,y=0,width=self.px(48),relheight=1)
        self.feed=self.label(bar,'Görüntü bekleniyor',11,DIM)
        self.feed.place(x=self.px(55),rely=.5,anchor='w')
        self.button(bar,'Hafıza',self.memory).pack(side='right',padx=self.px(3))
        self.cycle=self.button(bar,'Sonraki',self.next_target)
        self.cycle.pack(side='right')
        self.cycle.config(state='disabled')

    def outline(self,box=None):
        if not box or not self.target:
            for win in self.outlines:
                win.withdraw()
            return
        x,y,r,b=box
        if any(owner(i,j)!=self.target.hwnd for i in (x+2,(x+r)//2,r-3) for j in (y+2,(y+b)//2,b-3)):
            return self.outline()
        while len(self.outlines)<4:
            win=tk.Toplevel(self.root,bg=ACCENT)
            win.withdraw()
            win.overrideredirect(True)
            win.attributes('-topmost',True,'-alpha',.83)
            win.update_idletasks()
            h=u.GetAncestor(win.winfo_id(),2)
            u.SetWindowLongW(h,-20,u.GetWindowLongW(h,-20)|0x080000a0)
            self.outlines.append(win)
        for win,(a,d,w,h) in zip(self.outlines,[(x-2,y-2,r-x+4,2),(x-2,b,r-x+4,2),
                                                (x-2,y,2,b-y),(r,y,2,b-y)]):
            if win.state()=='withdrawn':
                win.geometry(f'{w}x{h}+{max(0,a)}+{max(0,d)}')
                win.deiconify()
                win.update_idletasks()
            u.SetWindowPos(u.GetAncestor(win.winfo_id(),2),-1,a,d,w,h,0x10)

    def release(self):
        for t in self.targets:
            t.closed=True
        self.targets=[]
        self.target=self.pending=None
        self.retry=0
        self.outline()
        self.feed.config(text='İzleme kapalı',fg=DIM)
        self.thumb.config(image='')
        self.last_photo=None
        self.cycle.config(state='disabled')

    def bind_target(self,t):
        self.target=t
        self.pending=None
        self.cached=self.last=self.theme_frame=self.rejected_theme=self.awaiting=None
        self.palette_reader=self.frame=None
        if not getattr(self,'keep_position',False):
            self.pos=None
        self.keep_position=False
        self.manual={}
        self.errors=[]
        self.preview=START
        self.hide_question()
        self.clear()
        self.outline()
        self.stamp=''
        self.thumb.config(image='')
        self.feed.config(text='Bağlanıyor…',fg=DIM)
        self.cycle.config(state='normal' if len(self.targets)>1 else 'disabled')
        self.say('Tahta kontrol ediliyor…')

    def next_target(self):
        if len(self.targets)>1:
            self.bind_target(self.targets[(self.targets.index(self.target)+1)%len(self.targets)])

    def capture(self):
        if not self.pending:
            if monotonic()<self.retry:
                return
            if not self.target:
                self.feed.config(text='Tahta aranıyor…',fg=ACCENT)
            self.pending=Snapshot(self.target.read if self.target else discover)
            return
        if self.pending.q.empty():
            if monotonic()-self.pending.start>1.5:
                self.lost('Pencere yanıt vermiyor.')
            return
        job,self.pending=self.pending,None
        result=job.q.get()
        if isinstance(result,Exception) or monotonic()-job.start>2.5:
            self.retry=monotonic()+.6
            return self.lost('Görüntü alınamadı. Yeniden deneniyor…')
        if not self.target:
            self.targets=[t for t in result if t.pid!=os.getpid()]
            if not self.targets:
                self.retry=monotonic()+1
                return self.lost('Tahta bulunamadı. Tahtayı gösterin veya Tahta seç’e basın.')
            self.bind_target(self.targets[0])
            self.place_beside_board_for_target()
            return
        if not result:
            return self.lost(self.target.reason)
        self.retry=0
        im,box=result
        self.box=list(box)
        self.outline(box)
        self.stamp=strftime('%H:%M:%S')
        self.feed.config(text='Canlı  ·  '+self.stamp,fg=INK)
        thumb=im.resize((self.px(48),)*2)
        self.last_photo=ImageTk.PhotoImage(thumb,master=self.root)
        self.thumb.config(image=self.last_photo)
        return squares(im,self.rev.get())

    def place_beside_board_for_target(self):
        from pencere import rect,offset
        try:
            x,y,*_=rect(self.target.hwnd)
            self.box=list(offset(self.target.local,x,y))
            self.place_beside_board()
        except OSError:
            pass

    def lost(self,reason):
        self.outline()
        self.feed.config(text='Bekliyor  '+self.stamp,fg=WARN)
        self.thumb.config(image='')
        self.pause_view()
        self.say(reason,True)

    def correct(self):
        if not self.errors or self.frame is None:
            return self.edit()
        frame=self.frame.copy()
        todo=list(self.errors)
        win=tk.Toplevel(self.root,bg=BG)
        win.transient(self.root)
        win.title('Belirsiz kareler')
        win.grab_set()
        title=self.label(win,'',14,INK,True)
        title.pack(pady=10)
        tile=tk.Label(win,bd=0)
        tile.pack()
        choices=tk.Frame(win,bg=BG)
        choices.pack(padx=12,pady=10)
        def show():
            i=todo[0]
            title.config(text=f'{name(i)}   ·   {len(todo)} kare kaldı')
            tile.im=photo(win,frame[i],94)
            tile.config(image=tile.im)
        def choose(p):
            i=todo[0]
            if not self.engine or self.paused or self.frame is None or not np.array_equal(frame,self.frame):
                win.destroy()
                return self.say('Görüntü değişti. Güncel kareleri kontrol edin.',True)
            items=[(a,k) for a,k in self.corrections.items if np.abs(a-frame[i]).mean()>=2]
            try:
                self.corrections.save((items+[(frame[i],p)])[-64:])
            except OSError as e:
                return messagebox.showerror('Hafıza',str(e),parent=win)
            todo.pop(0)
            self.last=self.cached=None
            if todo:
                show()
            else:
                win.destroy()
        for j,p in enumerate(PIECES):
            if j%6==0:
                self.label(choices,'Beyaz' if j==0 else 'Siyah',12).grid(row=j//6,column=0)
            tk.Button(choices,text=GLYPH[p],command=lambda k=p:choose(k),font=('Segoe UI Symbol',20),
                      bg='#9c9078',fg='white' if j<6 else 'black',width=2,bd=0).grid(row=j//6,column=j%6+1,padx=2,pady=2)
        self.button(win,'Boş kare',lambda:choose('.')).pack(pady=(0,10))
        self.button(win,'Tüm konumu düzenle',lambda:(win.destroy(),self.edit()),flat=True).pack(pady=(0,8))
        show()
        self.window_theme(win)

    def memory(self):
        resume=bool(self.engine)
        if resume:
            self.stop()
        win=tk.Toplevel(self.root,bg=BG)
        win.title('Taş hafızası')
        win.transient(self.root)
        win.grab_set()
        self.label(win,'Taş hafızası',18,INK,True).pack(anchor='w',padx=16,pady=12)
        combo=ttk.Combobox(win,state='readonly',width=32)
        combo.pack(padx=16)
        grid=tk.Frame(win,bg=BG)
        grid.pack(padx=14,pady=12)
        self.label(win,'Silmek istediğiniz örneğe tıklayın.',12,DIM).pack(pady=(0,12))
        def redraw(event=None):
            j=max(0,combo.current())
            combo['values']=['Düzeltmeler']+[f'Taş seti {i+1}' for i in range(len(self.readers))]
            combo.current(min(j,len(self.readers)))
            j=combo.current()
            for child in grid.winfo_children():
                child.destroy()
            if j:
                r=self.readers[j-1]
                items=[(i,r.reference[i],r.labels[i]) for i in r.ids]
            else:
                items=[(i,a,p) for i,(a,p) in enumerate(self.corrections.items)]
            if not items:
                self.label(grid,'Kayıtlı düzeltme yok.',12,DIM).pack()
            for k,(i,a,p) in enumerate(items):
                btn=tk.Button(grid,bg=PANEL,bd=0,command=lambda n=i:remove(j,n))
                btn.im=photo(win,a,self.px(38))
                btn.config(image=btn.im,text=GLYPH.get(p,'–'),compound='top',fg='white' if p.isupper() else ACCENT)
                btn.grid(row=k//8,column=k%8,padx=2,pady=2)
        def remove(j,i):
            if not messagebox.askyesno('Taş hafızası','Seçilen örnek silinsin mi?',parent=win):
                return
            if j:
                from hafiza import rebuild
                readers=self.readers.copy()
                r=readers[j-1]
                labels=r.labels.copy()
                labels[i]='?'
                tiles=r.reference.copy()
                tiles[i]=r.bg[i]
                if len(set(labels)&set(PIECES))<2:
                    return messagebox.showinfo('Taş hafızası','Bir sette en az iki farklı taş kalmalı.',parent=win)
                readers[j-1]=rebuild(tiles,labels,r.noise)
                save_library(self.library,readers)
                self.readers=readers
                self.reader=readers[0]
                self.palette_reader=None
            else:
                self.corrections.save([item for n,item in enumerate(self.corrections.items) if n!=i])
            self.manual={}
            self.cached=None
            redraw()
        def close():
            win.destroy()
            if resume:
                self.start()
        combo.bind('<<ComboboxSelected>>',redraw)
        redraw()
        win.protocol('WM_DELETE_WINDOW',close)
        self.window_theme(win)

