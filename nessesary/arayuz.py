"""Native Windows controls and board rendering."""
from functools import lru_cache
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog
from PIL import Image, ImageDraw, ImageFont, ImageTk
from konum import PIECES,name
from motor import Settings, MODES, RANGES, DEFAULT
import motorlar

# "Yapı": göz yormayan koyu lacivert + tok koyu sarı (kehribar/altın).
BG='#0b101d'
PANEL='#121a2e'
HOVER='#1a2540'
INK='#dce1ec'
DIM='#8391ad'
ACCENT='#b8922e'
ACCENT_OVER='#caa33b'
WARN='#c47268'
LINE='#233152'
MONO='Cascadia Mono'
HEAD='Bahnschrift SemiBold'
GLYPH=dict(zip(PIECES,'♚♛♜♝♞♟♚♛♜♝♞♟'))


@lru_cache(maxsize=64)
def piece_image(piece,cell):
    n=cell*4
    font=ImageFont.truetype('seguisym.ttf',int(n*.96))
    im=Image.new('RGBA',(n,n))
    d=ImageDraw.Draw(im)
    glyph=GLYPH[piece]
    a,b,c,e=d.textbbox((0,0),glyph,font=font)
    xy=((n-a-c)//2,(n-b-e)//2)
    light=piece.isupper()
    d.text(xy,glyph,font=font,fill='#fffcf2' if light else '#222522',
           stroke_width=max(1,int(n*.019)) if light else 1,stroke_fill='#332e27' if light else '#141912')
    return im.resize((cell,cell),Image.Resampling.LANCZOS)


FULL_MOVE='#78dba4'
LIMITED_MOVE='#ff8b87'


def paint(canvas,board,reverse,errors=(),move='',comparison=''):
    cell=int(canvas['width'])//8
    key=(board,reverse,tuple(errors),move,comparison,cell)
    if getattr(canvas,'board_key',None)==key:
        return
    size=cell*8
    im=Image.new('RGB',(size,size))
    d=ImageDraw.Draw(im)
    font=ImageFont.truetype('segoeuib.ttf',max(9,int(cell*.19)))
    for i,p in enumerate(board):
        j=63-i if reverse else i
        x,y=j%8*cell,j//8*cell
        dark=(j%8+j//8)%2
        color=('#c7c3b8','#63718c')[dark]
        if move and not comparison and name(i) in (move[:2],move[2:4]):
            color='#c29b38' if name(i)==move[2:4] else '#a3812b'
        if i in errors:
            color=WARN
        d.rectangle((x,y,x+cell-1,y+cell-1),fill=color)
        if p!='.':
            tile=piece_image(p,cell)
            im.paste(tile,(x,y),tile)
        ink=('#505d75','#d0cdc4')[dark]
        if x==0:
            d.text((x+2,y+1),name(i)[1],anchor='lt',fill=ink,font=font)
        if j//8==7:
            d.text((x+cell-2,y+cell-2),name(i)[0],anchor='rb',fill=ink,font=font)
    canvas.image=ImageTk.PhotoImage(im,master=canvas)
    canvas.delete('all')
    canvas.create_image(0,0,anchor='nw',image=canvas.image)
    arrows=((move,LIMITED_MOVE),(comparison,FULL_MOVE)) if comparison else ((move,BG),)
    for n,(arrow,color) in enumerate(arrows):
        if not arrow:
            continue
        # Keep the centres clear so both pieces remain legible on captures.
        from konum import index
        import math
        a,b=index(arrow[:2]),index(arrow[2:4])
        if reverse:
            a,b=63-a,63-b
        x,y=(a%8+.5)*cell,(a//8+.5)*cell
        dx,dy=(b%8-a%8)*cell,(b//8-a//8)*cell
        ratio=cell/math.hypot(dx,dy)
        start=.34*ratio
        end=1-(.32 if board[index(arrow[2:4])]!='.' else .06)*ratio
        if comparison and move[:4]==comparison[:4]:
            offset=cell*.08*(1 if n else -1)
            length=math.hypot(dx,dy)
            x,y=x-dy/length*offset,y+dx/length*offset
        canvas.create_line(x+start*dx,y+start*dy,x+end*dx,y+end*dy,
            fill=color,width=max(2,round(cell*.065)),capstyle='round',
            arrow='last',arrowshape=(cell*.16,cell*.21,cell*.105))
    canvas.board_key=key


class View:
    def px(self,n):
        return round(n*self.scale)

    def font(self,n=13,bold=False,family=None):
        return (family or ('Segoe UI Semibold' if bold else 'Segoe UI'),-self.px(n))

    def tag(self,parent,text,color=DIM):
        return tk.Label(parent,text=text,bg=parent['bg'],fg=color,font=self.font(10,family=MONO),padx=0,pady=0,bd=0)

    def label(self,parent,text='',size=13,color=INK,bold=False,family=None,**kw):
        return tk.Label(parent,text=text,bg=parent['bg'],fg=color,font=self.font(size,bold,family),
                        padx=0,pady=0,bd=0,**kw)

    def button(self,parent,text,action,primary=False,icon=False,flat=False):
        base=ACCENT if primary else (parent['bg'] if flat else PANEL)
        over=ACCENT_OVER if primary else HOVER
        fg=BG if primary else INK
        b=tk.Button(parent,text=text,command=action,bg=base,fg=fg,activebackground=over,
            activeforeground=fg,relief='flat',overrelief='flat',bd=0,
            font=('Segoe MDL2 Assets',-self.px(16)) if icon else self.font(13,True),
            cursor='hand2',highlightthickness=0,padx=self.px(9),pady=self.px(7))
        b.over=over
        b.bind('<Enter>',lambda e:b.config(bg=b.over))
        b.bind('<Leave>',lambda e:b.config(bg=b.base))
        b.base=base
        b.bind('<Return>',lambda e:b.invoke())
        b.bind('<FocusIn>',lambda e:b.config(relief='groove',bd=1))
        b.bind('<FocusOut>',lambda e:b.config(relief='flat',bd=0))
        return b

    def line(self,parent):
        tk.Frame(parent,height=1,bg=LINE).pack(fill='x',pady=self.px(10))

    def window_theme(self,window):
        import ctypes
        window.update_idletasks()
        try:
            hwnd=ctypes.c_void_p(ctypes.windll.user32.GetParent(window.winfo_id()))
            dark=ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd,20,ctypes.byref(dark),4)
        except (AttributeError,OSError):
            pass

    def brand(self,parent,size):
        assets=Path(__file__).resolve().parent/'assets'
        n=self.px(size)
        label=self.label(parent,'')
        try:
            with Image.open(assets/'yapi.png') as src:
                image=src.convert('RGBA').resize((n,n),Image.Resampling.LANCZOS)
            label.logo=ImageTk.PhotoImage(image,master=parent)
            label.config(image=label.logo)
        except OSError:
            label.config(text='♜',fg=ACCENT,font=('Segoe UI Symbol',-n))
        label.pack(side='left')

    def setup_style(self):
        root=self.root
        try:
            root.iconbitmap(default=str(Path(__file__).resolve().parent/'assets'/'yapi.ico'))
        except tk.TclError:
            pass
        self.scale=min(root.winfo_fpixels('1i')/96,(root.winfo_screenheight()-106)/795)
        self.scale=max(.76,self.scale)
        root.option_add('*Font',self.font())
        root.option_add('*TCombobox*Listbox.background',PANEL)
        root.option_add('*TCombobox*Listbox.foreground',INK)
        st=ttk.Style()
        st.theme_use('clam')
        st.configure('.',background=BG,foreground=INK,font=self.font(),fieldbackground=PANEL,
                     bordercolor=LINE,lightcolor=LINE,darkcolor=LINE,arrowcolor=INK,insertcolor=INK)
        st.configure('TButton',padding=(9,7),background=PANEL,borderwidth=0)
        st.map('TButton',background=[('active',HOVER)])
        st.configure('Go.TButton',background=ACCENT,foreground=BG)
        st.map('Go.TButton',background=[('active',ACCENT_OVER)])
        st.map('TCheckbutton',background=[('active',PANEL)],indicatorbackground=[('selected',ACCENT)])
        st.map('TCombobox',fieldbackground=[('readonly',PANEL)],foreground=[('readonly',INK)])

    def build(self):
        px=self.px
        size=8*px(44)
        self.size=size
        main=tk.Frame(self.root,bg=BG)
        main.pack(padx=px(18),pady=px(14))
        def row(height,top=0,bg=BG):
            f=tk.Frame(main,bg=bg,width=size,height=px(height))
            f.pack(pady=(px(top),0))
            f.pack_propagate(False)
            return f
        header=row(40)
        self.brand(header,38)
        title=tk.Frame(header,bg=BG)
        title.pack(side='left',padx=px(9))
        self.label(title,'YAPI',20,INK,family=HEAD).pack(anchor='w')
        self.tag(title,'HER ŞEYİN ARKASINDA').pack(anchor='w')
        self.button(header,'Ayarlar',self.settings_dialog).pack(side='right',fill='y')
        self.button(header,'?',self.help,flat=True).pack(side='right',padx=px(4))
        self.top_button=self.button(header,'Üstte tut',self.toggle_topmost)
        self.top_button.config(font=self.font(11,True),padx=px(6))
        self.top_button.pack(side='right',fill='y')
        tk.Frame(main,width=size,height=1,bg=LINE).pack(pady=(px(10),0))
        strip=row(21,6)
        self.indicator=self.label(strip,'■',10,DIM)
        self.indicator.pack(side='left',padx=(0,px(6)))
        self.source=self.label(strip,'',11,DIM)
        self.source.config(font=self.font(10,family=MONO))
        self.source.pack(side='left')
        bar=row(34,10)
        for j,(title,action) in enumerate([('Tahta seç',self.select),('Kalibre et',self.calibrate),
                                           ('',self.change_side)]):
            b=self.button(bar,title,action)
            b.place(relx=j/3,relwidth=1/3,x=px(2 if j else 0),width=-px(4 if j==1 else 2),relheight=1)
        self.direction=b
        self.controls(row)
        self.canvas=tk.Canvas(main,width=size,height=size,bg=PANEL,highlightthickness=0)
        self.canvas.pack(pady=(px(10),0))
        info=row(27,4)
        self.turn=self.label(info,'Başlangıç dizilimi',12,DIM)
        self.turn.pack(side='left')
        self.button(info,'Taşları düzelt',self.correct,flat=True).pack(side='right',fill='y')
        summary=row(83,6,PANEL)
        tk.Frame(summary,bg=ACCENT,width=px(2)).place(x=0,y=0,relheight=1)
        self.mode_label=self.tag(summary,'')
        self.mode_label.place(x=px(13),y=px(8))
        self.best=self.label(summary,'Hamle bekleniyor',22,INK,family=HEAD)
        self.best.place(x=px(12),y=px(26))
        self.score=self.label(summary,'Değerlendirme beyaz açısından',12,DIM)
        self.score.place(x=px(13),y=px(58))
        self.quick=tk.Frame(summary,bg=PANEL)
        self.eval_bar=tk.Canvas(main,width=size,height=px(3),highlightthickness=0,bg=LINE)
        self.eval_bar.pack()
        self.status=self.label(row(49,5),'',12,DIM,anchor='w',justify='left',wraplength=size-2)
        self.status.pack(fill='both',expand=True)
        self.action=self.button(row(44,2),'Yapıyı başlat',lambda:self.stop() if self.engine else self.start(),True)
        self.action.config(font=self.font(15,family=HEAD))
        self.action.pack(fill='both',expand=True)

    def show_question(self,turn,rights,targets):
        panel=self.quick
        for child in panel.winfo_children():
            child.destroy()
        self.quick_rights={}
        self.ep_choice=tk.StringVar(self.root,'–')
        panel.place(x=0,y=0,relwidth=1,relheight=1)
        panel.lift()
        line=tk.Frame(panel,bg=PANEL)
        line.pack(fill='x',padx=self.px(5),pady=self.px(4))
        if rights:
            self.label(line,'Rok',11,DIM).pack(side='left')
            for key in rights:
                var=tk.BooleanVar(self.root,False)
                self.quick_rights[key]=var
                text=('B' if key.isupper() else 'S')+(' kısa' if key.upper()=='K' else ' uzun')
                tk.Checkbutton(line,text=text,font=self.font(11),variable=var,selectcolor=BG,
                     bg=PANEL,fg=INK,activebackground=PANEL,activeforeground=ACCENT,
                     highlightthickness=0,bd=0,padx=0).pack(side='left')
        elif not targets:
            self.label(line,'Sıra kimde?',13,DIM,True).pack(side='left')
        if targets:
            ttk.Combobox(line,textvariable=self.ep_choice,width=3,state='readonly',
                         values=['–']+[name(i) for i in targets]).pack(side='right')
            if len(rights)<3:
                self.label(line,'Geçerken',11,DIM).pack(side='right')
        for white,label in ((True,'Beyaz oynar'),(False,'Siyah oynar')):
            b=self.button(panel,label,lambda side=white:self.answer(side),primary=turn==white)
            b.place(relx=0 if white else .5,relwidth=.5,y=self.px(37),height=self.px(39),
                    x=self.px(4),width=-self.px(8))

    def change_side(self):
        if self.automatic:
            self.automatic=False
            self.rev.set(False)
        elif not self.rev.get():
            self.rev.set(True)
        else:
            self.automatic=True
        self.flip()

    def update_controls(self):
        self.top_button.base='#1b2236' if self.topmost else PANEL
        self.top_button.over='#242e47' if self.topmost else HOVER
        self.top_button.config(text='Üstte tut ✓' if self.topmost else 'Üstte tut',
            bg=self.top_button.base,fg='#cfa840' if self.topmost else DIM,
            activeforeground='#cfa840' if self.topmost else INK,
            activebackground=self.top_button.over)
        selected=f'{self.box[2]-self.box[0]} × {self.box[3]-self.box[1]} px' if self.box else 'Oto arama'
        state='Kalibre edildi' if self.reader else 'Oto kalibrasyon'
        motor='Motor seçin' if not motorlar.available(self.path) else ('Tahta bekleniyor' if self.paused else 'İzleniyor' if self.engine else 'Beklemede')
        self.indicator.config(fg=ACCENT if (self.paused or self.engine) else DIM)
        self.source.config(text=f'{motor}  ·  {selected}  ·  {state}'.upper(),fg=ACCENT if self.paused else DIM)
        side='Siyah' if self.rev.get() else 'Beyaz'
        self.direction.config(text=('Oto · '+side) if self.automatic else side+' altta')
        s=self.settings
        limited=s.mode=='elo' or (s.mode=='skill' and s.skill<20)
        strength=f'{s.elo} ELO' if s.mode=='elo' else f'{s.skill}/20'
        heading=f'GÜÇ SINIRLI  ·  {strength}' if limited else 'TAM GÜÇ'
        self.mode_label.config(text=f'{motorlar.title(self.path,DEFAULT)}  ·  {heading}  ·  {s.ms} MS',fg=WARN if limited else DIM)
        running=bool(self.engine)
        self.action.config(text='Yapıyı durdur' if running else 'Yapıyı başlat')
        self.action.base='#261c26' if running else ACCENT
        self.action.over='#332533' if running else ACCENT_OVER
        fg='#d9948c' if running else BG
        self.action.config(bg=self.action.base,fg=fg,activebackground=self.action.over,activeforeground=fg)

    def evaluation(self,kind=None,n=0):
        import math
        self.eval_bar.delete('all')
        if kind:
            fraction=(1 if n>0 else 0) if kind=='mate' else .5+.48*math.tanh(n/400)
            self.eval_bar.create_rectangle(0,0,self.size*fraction,self.px(4),width=0,fill=ACCENT)

    def settings_dialog(self):
        resume=bool(self.engine)
        self.stop()
        win=tk.Toplevel(self.root,bg=BG)
        win.title('Motor ayarları')
        win.transient(self.root)
        if self.topmost:
            win.attributes('-topmost',True)
        win.resizable(False,False)
        win.grab_set()
        px=self.px
        body=tk.Frame(win,bg=BG)
        body.pack(padx=px(20),pady=px(17))
        width=px(368)
        def row(h=34,top=5):
            f=tk.Frame(body,bg=BG,width=width,height=px(h))
            f.pack(pady=(px(top),0))
            f.pack_propagate(False)
            return f
        heading=row(36,0)
        self.brand(heading,32)
        self.label(heading,'Yapının ayarları',21,INK,family=HEAD).pack(side='left',padx=px(10))
        tk.Frame(body,width=width,height=1,bg=LINE).pack(pady=(px(6),0))
        path=tk.StringVar(win,self.path)
        motor_header=row(25,7)
        self.label(motor_header,'Analiz motoru',13,DIM,True).pack(side='left')
        def browse():
            item=filedialog.askopenfilename(parent=win,title='Stockfish tabanlı motor seçin',
                                            filetypes=[('UCI motoru','*.exe')])
            if item:
                choose(item)
        self.button(motor_header,'Dosyadan seç…',browse,flat=True).pack(side='right',fill='y')
        motor_tabs=row(36,3)
        motors={}
        def choose(item):
            path.set(item)
            for key,b in motors.items():
                active=key==item
                b.base=ACCENT if active else PANEL
                b.over=ACCENT_OVER if active else HOVER
                b.config(bg=b.base,activebackground=b.over,fg=BG if active else INK,
                         activeforeground=BG if active else INK)
            if item not in motors:
                msg.config(text=Path(item).name[:44] if item else 'Bir motor seçin.')
            else:
                msg.config(text='')
        for i,(key,title) in enumerate([(str(DEFAULT),'Stockfish 19'),*motorlar.YAPI.items()]):
            b=self.button(motor_tabs,title,lambda k=key:choose(k))
            b.place(relx=i/3,relwidth=1/3,width=-2,relheight=1)
            motors[key]=b
        self.label(row(20,8),'Oyun gücü',13,DIM,True).pack(side='left')
        mode=tk.StringVar(win,self.settings.mode)
        show_full=tk.BooleanVar(win,self.settings.show_full)
        values={k:tk.StringVar(win,str(getattr(self.settings,k))) for k in RANGES}
        tabs=row(36)
        buttons={}
        for j,(key,title) in enumerate(MODES.items()):
            b=self.button(tabs,title,lambda k=key:select(k))
            b.place(relx=j/3,relwidth=1/3,width=-2,relheight=1)
            buttons[key]=b
        note=self.label(row(45),'',12,DIM,justify='left',wraplength=width-2)
        note.pack(side='left')
        fields={}
        def field(key,title):
            low,high=RANGES[key]
            f=row(53,6)
            title_widget=self.label(f,title,14,INK,True)
            title_widget.place(x=0,y=0)
            spin=tk.Spinbox(f,name=key,from_=low,to=high,increment=1,textvariable=values[key],width=7,
                    bg=PANEL,fg=INK,buttonbackground=LINE,insertbackground=INK,
                    justify='center',bd=0,highlightthickness=1,highlightbackground=LINE,
                    highlightcolor=ACCENT,font=self.font(14,True))
            spin.place(relx=1,x=-1,y=0,anchor='ne',height=px(25),width=px(83))
            scale=tk.Scale(f,name=key+'_slider',orient='horizontal',from_=low,to=high,showvalue=False,
                bg=BG,fg=INK,troughcolor=LINE,
                activebackground=ACCENT,sliderrelief='flat',bd=0,highlightthickness=0,
                width=px(10),sliderlength=px(18),cursor='hand2')
            scale.configure(bg=ACCENT)
            scale.place(x=0,y=px(32),relwidth=1,height=px(12))
            # Set the scale variable directly so typing does not move the caret.
            number=tk.IntVar(win,int(values[key].get()))
            scale.config(variable=number)
            def sync(*_):
                v=values[key].get()
                if v.isascii() and v.isdigit() and len(v)<7 and low<=int(v)<=high:
                    if number.get()!=int(v):
                        number.set(int(v))
            def slide(*_):
                v=str(number.get())
                if values[key].get()!=v:
                    values[key].set(v)
            number.trace_add('write',slide)
            values[key].trace_add('write',sync)
            fields[key]=(f,spin,number)
            return f
        slot=row(53)
        for key,title in [('skill','Beceri seviyesi  ·  0–20'),('elo','Hedef Elo  ·  1320–3190')]:
            f=field(key,title)
            f.pack_forget()
        full=self.label(slot,'Beceri seviyesi 20   ·   Elo sınırı kapalı',14,ACCENT,True)
        def select(key):
            mode.set(key)
            for k,b in buttons.items():
                b.base=ACCENT if k==key else PANEL
                b.over=ACCENT_OVER if k==key else HOVER
                b.config(bg=b.base,fg=BG if k==key else INK,activebackground=b.over,activeforeground=BG if k==key else INK)
            for k in ('skill','elo'):
                fields[k][0].place_forget()
            full.place_forget()
            if key=='full':
                full.place(x=0,rely=.5,anchor='w')
            else:
                fields[key][0].place(in_=slot,relwidth=1,relheight=1)
                fields[key][0].lift()
            note.config(text={'full':'Motor, verilen sürede bulduğu en iyi hamleyi önerir.',
                 'skill':'20 altında motor bilerek hata yapabilir ve daha zayıf hamleler seçebilir.',
                 'elo':'Hedef Elo yaklaşık bir değerdir. Bu bilgisayarda ölçülmüş bir derece değildir.'}[key])
        select(mode.get())
        ttk.Checkbutton(row(28),text='Tam güç hamlesini göster (güç sınırlıyken)',
                        variable=show_full).pack(side='left')
        self.line(body)
        field('ms','Düşünme süresi (ms)')
        field('threads','İş parçacığı sayısı')
        self.label(row(25),'100–30.000 ms   ·   En fazla '+str(RANGES['threads'][1])+' iş parçacığı',12,DIM).pack(side='left')
        msg=self.label(row(30),'',12,WARN)
        msg.pack(side='left')
        choose(path.get())
        def finish():
            win.destroy()
            if resume:
                self.start()
        def apply():
            data={}
            for key,v in values.items():
                low,high=RANGES[key]
                s=v.get().strip()
                if key in MODES and key!=mode.get():
                    data[key]=int(s) if s.isascii() and s.isdigit() and len(s)<7 and low<=int(s)<=high else getattr(self.settings,key)
                    continue
                if not (s.isascii() and s.isdigit() and len(s)<7 and low<=int(s)<=high):
                    msg.config(text=f'{low} ile {high} arasında bir tam sayı girin.')
                    fields[key][1].focus_set()
                    return
                data[key]=int(s)
            if not motorlar.available(path.get()):
                msg.config(text='Motor bulunamadı. Bir motor seçin.')
                return
            old=self.settings,self.path
            self.settings,self.path=Settings(mode=mode.get(),show_full=show_full.get(),**data),path.get()
            try:
                self.save()
            except OSError:
                self.settings,self.path=old
                msg.config(text='Ayarlar yazılamadı. Klasör izinlerini kontrol edin.')
                return
            self.say('Motor ayarları kaydedildi.')
            finish()
        def defaults():
            for k,v in values.items():
                v.set(str(getattr(Settings(),k)))
            choose(str(DEFAULT))
            show_full.set(Settings().show_full)
            select('full')
            msg.config(text='')
        footer=row(39)
        self.button(footer,'Varsayılanlar',defaults,flat=True).pack(side='left',fill='y')
        self.button(footer,'Kaydet',apply,True).pack(side='right',fill='y')
        self.button(footer,'İptal',finish).pack(side='right',fill='y',padx=px(7))
        win.bind('<Escape>',lambda e:finish())
        win.protocol('WM_DELETE_WINDOW',finish)
        self.window_theme(win)
        win.update_idletasks()
        x=max(0,min(self.root.winfo_rootx(),win.winfo_screenwidth()-win.winfo_reqwidth()-16))
        y=max(0,min(self.root.winfo_rooty(),win.winfo_screenheight()-win.winfo_reqheight()-90))
        win.geometry(f'+{x}+{y}')

