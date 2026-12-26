import ctypes
import json
import os
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import queue
import numpy as np
from PIL import ImageGrab
from konum import Position, PIECES, START, name, index
from tani import Reader, squares, grid_box
from alan import locate
from izleme import (direction, continuation, last_move, infer_transition,
                    valid_turns, possible_rights, possible_ep)
from motor import Engine, DEFAULT

ROOT=Path(__file__).resolve().parent
EXE_DATA=os.environ.get('YAPI_EXE_DATA')
DATA=Path(EXE_DATA).resolve() if EXE_DATA else ROOT
CONFIG=DATA/'ayarlar.json'
REF=DATA/'sablon.npy'
from arayuz import View, BG, INK, ACCENT, WARN, DIM, PANEL, HOVER, GLYPH, HEAD, FULL_MOVE, LIMITED_MOVE, paint
from motor import Settings
from dataclasses import asdict, replace
NAMES=dict(zip('kqrbnp',['Şah','Vezir','Kale','Fil','At','Piyon']))
USER=ctypes.windll.user32


from takip import Tracking
from pencere import Target,owner
from siniflandir import predict
from ogrenme import transfer
from hafiza import save_library,load_library,adapt,first_move

class App(Tracking,View):
    def __init__(self,root):
        self.root=root
        self.init_tracking(DATA)
        root.title('Yapı')
        root.configure(bg=BG)
        root.resizable(False,False)
        root.protocol('WM_DELETE_WINDOW',self.exit)
        self.setup_style()
        self.settings=Settings()
        self.box=self.reader=self.engine=self.pos=self.frame=None
        self.readers=[]
        self.comparison_engine=None
        self.comparison=None
        self.primary=None
        self.theme_frame=None
        self.general_cache=None
        self.rejected_theme=None
        self.palette_reader=None
        self.path=str(DEFAULT) if DEFAULT.exists() else ''
        self.rev=tk.BooleanVar()
        self.topmost=False
        self.active=False
        self.automatic=True
        self.paused=False
        self.cached=None
        self.last=None
        self.awaiting=None
        self.question=None
        self.recovered=False
        self.token=0
        self.history=[]
        self.preview=START
        self.errors=[]
        self.manual={}
        try:
            cfg=json.loads(CONFIG.read_text(encoding='utf8'))
            self.box=cfg['box']
            saved_path=cfg.get('path','')
            self.path=saved_path if saved_path and Path(saved_path).is_file() else (str(DEFAULT) if DEFAULT.is_file() else '')
            self.rev.set(cfg['reverse'])
            self.topmost=cfg.get('topmost') is True
            try:
                self.settings=Settings(**cfg.get('engine',{}))
            except (ValueError,TypeError):
                self.settings=Settings()
            if self.library.exists():
                self.readers=load_library(self.library)
                self.reader=self.readers[0] if self.readers else None
            elif REF.exists():
                # One template set per site/theme; older files hold a single set.
                stack=np.load(REF,allow_pickle=False)
                self.readers=[Reader(t) for t in (stack[None] if stack.ndim==4 else stack)]
                self.reader=self.readers[0]
        except Exception:
            self.reader=None
            self.readers=[]
        root.attributes('-topmost',self.topmost)
        self.build()
        self.refresh()
        self.say('Tahtayı ayrı bir pencerede gösterin. Yapıyı başlat en büyük tahtayı otomatik bulur.')
        self.window_theme(root)
        self.place_beside_board()
        root.after(150,self.tick)

    def place_beside_board(self):
        if not self.box:
            return
        self.root.update_idletasks()
        left,top,right,bottom=self.box
        w,h=self.root.winfo_reqwidth(),self.root.winfo_reqheight()
        screen=self.root.winfo_screenwidth()
        height=self.root.winfo_screenheight()
        if not (0<=left<right<=screen and 0<=top<bottom<=height):
            return
        # Leave room for the title bar, window frame and taskbar.
        choices=[(right+24,top),(left-w-32,top),(left,bottom+20),(left,top-h-68)]
        for x,y in choices:
            y=min(y,max(0,height-h-115))
            if 0<=x and x+w+20<=screen and y>=0 and (
                    x>=right or x+w+16<=left or y>=bottom or y+h+60<=top):
                self.root.geometry(f'+{x}+{y}')
                return

    def refresh(self):
        self.update_controls()
        paint(self.canvas,self.preview,self.rev.get(),self.errors)

    def save(self,refresh=True):
        path='' if EXE_DATA and self.path and Path(self.path)==DEFAULT else self.path
        data=dict(box=self.box,path=path,reverse=self.rev.get(),engine=asdict(self.settings),topmost=self.topmost)
        temp=CONFIG.with_suffix('.tmp')
        temp.write_text(json.dumps(data,indent=2),encoding='utf8')
        temp.replace(CONFIG)
        if refresh:
            self.refresh()

    def toggle_topmost(self):
        previous=self.topmost
        try:
            self.topmost=not previous
            self.root.attributes('-topmost',self.topmost)
            self.save(refresh=False)
            self.update_controls()
        except (OSError,tk.TclError) as exc:
            self.topmost=previous
            self.root.attributes('-topmost',previous)
            self.update_controls()
            messagebox.showwarning('Üstte tut', 'Ayar kaydedilemedi. Önceki durum korundu.\n'+str(exc),parent=self.root)

    def say(self,s,warn=False):
        self.status.config(text=s,fg=WARN if warn else DIM)

    def clear(self):
        self.token+=1
        self.active=False
        self.evaluation()
        self.primary=self.comparison=None
        self.best.config(text='Hamle bekleniyor',fg=INK,font=self.font(22,family=HEAD))
        self.score.config(fg=DIM)
        self.score.config(text='Değerlendirme beyaz açısından')
        self.refresh()

    def stop(self):
        self.release()
        if self.engine:
            e,self.engine=self.engine,None
            e.close()
        if self.comparison_engine:
            engine,self.comparison_engine=self.comparison_engine,None
            engine.close()
        self.paused=False
        self.cached=self.theme_frame=self.rejected_theme=self.general_cache=None
        self.hide_question()
        self.clear()
        self.say('Durduruldu. Ekran okunmuyor.')

    def exit(self):
        self.stop()
        self.root.destroy()

    def reset(self):
        self.stop()
        self.last=self.cached=self.awaiting=None
        self.pos=None
        self.manual={}
        self.errors=[]
        self.frame=None
        self.preview=START
        self.turn.config(text='Örnek başlangıç dizilimi')
        self.save()

    def flip(self):
        # Changing the view must never erase the turn, rights or history.
        self.hide_question()
        self.last=self.cached=self.awaiting=None
        self.paused=False
        self.clear()
        self.say('Otomatik yön açık.' if self.automatic else 'Yön elle seçildi. Otomatik yön için tekrar değiştirin.')

    def select(self):
        self.stop()
        self.root.withdraw()
        overlay=tk.Toplevel(self.root)
        overlay.overrideredirect(True)
        x,y,w,h=[USER.GetSystemMetrics(i) for i in range(76,80)]
        overlay.geometry(f'{w}x{h}+0+0')
        overlay.attributes('-topmost',True,'-alpha',.34)
        c=tk.Canvas(overlay,bg='#102234',highlightthickness=0,cursor='crosshair')
        c.pack(fill='both',expand=True)
        c.create_text(w//2,40,text='Tahtanın üstüne tıklayın veya kabaca sürükleyin, kenarlar otomatik bulunur   •   Esc iptal',fill='white',font=('Segoe UI',18,'bold'))
        overlay.update_idletasks()
        USER.SetWindowPos(ctypes.c_void_p(USER.GetParent(overlay.winfo_id()) or overlay.winfo_id()),-1,x,y,w,h,64)
        start=[]
        overlay.protocol('WM_DELETE_WINDOW',lambda:finish())
        def drag(e):
            if start:
                c.delete('box')
                c.create_rectangle(*start,e.x,e.y,outline='#00ffff',width=5,tags='box')
        def finish(e=None):
            overlay.destroy()
            found=None
            if e and start:
                # Snap a click or rough drag to the real 8×8 grid on a clean capture.
                self.root.update()
                ctypes.windll.dwmapi.DwmFlush()
                try:
                    found=locate(ImageGrab.grab(all_screens=True),tuple(start),(e.x_root-x,e.y_root-y))
                except OSError:
                    pass
            hwnd=None
            if e and start:
                hwnd=owner(start[0]+x,start[1]+y)
            self.root.deiconify()
            if e and start:
                if found:
                    a,u,b,v=found[0]+x,found[1]+y,found[2]+x,found[3]+y
                else:
                    a,b=sorted((start[0]+x,e.x_root))
                    u,v=sorted((start[1]+y,e.y_root))
                if min(b-a,v-u)<240 or abs((b-a)-(v-u))>max(b-a,v-u)*.035:
                    self.say('Tahta bulunamadı. Tahtanın üstüne tıklayın; en az 240 × 240 piksel olmalı.',True)
                    return
                self.box=[a,u,b,v]
                self.chosen=hwnd
                self.reset()
                self.place_beside_board()
                self.say('Alan seçildi. Yapıyı başlat ile izlemeye geçin.')
        c.bind('<ButtonPress-1>',lambda e:start.extend([e.x,e.y]))
        c.bind('<B1-Motion>',drag)
        c.bind('<ButtonRelease-1>',finish)
        overlay.bind('<Escape>',lambda e:finish())
        overlay.grab_set()
        overlay.focus_force()

    def grab(self):
        im=ImageGrab.grab(bbox=tuple(self.box),all_screens=True)
        bounds=grid_box(im)
        if bounds is None:
            return None
        return squares(im.crop(bounds),self.rev.get())

    def templates(self,frame):
        if frame is None:
            raise ValueError('Tahtanın tüm kareleri görünmeli.')
        try:
            return Reader(frame),False
        except ValueError as original:
            if self.automatic:
                try:
                    return Reader(frame[::-1]),True
                except ValueError:
                    pass
            raise original

    def store_templates(self,reader,flip):
        # Most recent theme first; drop older partial snapshots subsumed by this theme.
        kept=[]
        for old in self.readers:
            if old is reader:
                continue
            if len(reader.ids)>=len(old.ids) and reader.read(old.reference)==(''.join(old.labels),[]):
                continue
            kept.append(old)
        self.readers=[reader]+kept[:11]
        save_library(self.library,self.readers)
        if flip:
            self.rev.set(not self.rev.get())
        self.reader=reader
        self.palette_reader=None
        self.cached=None
        self.save()

    def switch_theme(self,frame):
        """Use a verified opening, a known set, or the same pieces on new square colors."""
        try:
            self.store_templates(*self.templates(frame))
            return True
        except ValueError:
            pass
        opening=first_move(frame,self.automatic)
        if opening:
            self.store_templates(*opening)
            return True
        matches=[]
        for reader in self.readers:
            for candidate in (reader.recolor(frame),reader if reader is not self.reader else None):
                if candidate is None:
                    continue
                board,errors=candidate.read(frame)
                if not errors and board.count('K')==board.count('k')==1:
                    if valid_turns(board) or (self.automatic and valid_turns(board[::-1])):
                        matches.append((candidate,board))
        if not matches:
            learned=transfer(frame,self.pos,self.automatic) or (
                self.pos is not None and transfer(frame,None,self.automatic))
            if learned:
                self.store_templates(*learned)
                return True
        if not matches:
            learned=self.classify(frame)[2]
            if learned:
                self.store_templates(*learned)
                return True
        if not matches or len({board for _,board in matches})!=1:
            return False
        self.palette_reader=matches[0][0]
        self.cached=None
        return True

    def calibrate(self):
        self.stop()
        if not self.box:
            return self.say('Önce tahta alanını seçin.',True)
        if not messagebox.askokcancel('Başlangıç dizilimi','Tüm taşlar ilk yerinde, '+('siyah' if self.rev.get() else 'beyaz')+' altta ve tahta tamamen görünür olmalı. Devam edilsin mi?'):
            return
        self.root.update_idletasks()
        try:
            # Wait until the Windows compositor has removed the modal dialog.
            ctypes.windll.dwmapi.DwmFlush()
            a=self.grab()
            self.store_templates(*self.templates(a))
            self.reset()
            self.accept(Position())
            self.say('Kalibrasyon tamam. Önizlemeyi kontrol edip Yapıyı başlat’a basın.')
        except Exception as exc:
            self.say('Kalibrasyon başarısız. '+str(exc),True)
            messagebox.showwarning('Kalibrasyon başarısız',str(exc)+'\n\nTahtanın örtülmediğini, başlangıç dizilimini ve yönü kontrol edin. Alan fiziksel piksel cinsindedir.')

    def accept(self,p,move=None,recovered=False):
        self.hide_question()
        if not move:
            self.recovered=recovered
        self.pos=p
        if move:
            self.history.append(move)
        else:
            self.origin=p.fen()
            self.history=[]
        self.next={q.board:(m,q) for m,q in p.moves()}
        self.preview=p.board
        self.errors=[]
        self.accept_turn()
        self.clear()

    def start(self):
        self.stop()
        if self.chosen and self.box:
            try:
                self.targets=[Target(self.box,self.chosen)]
                self.bind_target(self.targets[0])
            except OSError:
                self.chosen=None
                self.targets=[]
        self.awaiting=None
        if not Path(self.path).is_file():
            return self.say('Ayarlar → Motor seç ile Stockfish .exe dosyasını gösterin.',True)
        self.engine=Engine(self.path,self.settings)
        if self.settings.show_full and self.settings.limited:
            self.comparison_engine=Engine(self.path,replace(self.settings,mode='full'))
        self.update_controls()
        self.last=None
        self.say('İki tutarlı görüntü bekleniyor…')

    def hide_question(self):
        self.question=None
        self.quick.place_forget()

    def answer(self,white):
        if not self.question or not self.engine or self.paused:
            return
        board,lit,turn,ep=self.question
        if self.last!=(board,(),lit) or self.preview!=board:
            return
        rights=''.join(k for k,v in self.quick_rights.items() if v.get())
        target=self.ep_choice.get()
        if ep is None and target not in ('','–'):
            ep=index(target)
        try:
            p=Position(board,white,rights,-1 if ep is None else ep).validate()
        except ValueError as exc:
            return self.say(str(exc),True)
        self.accept(p,recovered=True)
        self.last=None
        self.say('Tahta yeniden kontrol ediliyor…')

    def recover(self,board,lit):
        if self.question and self.question[:2]==(board,lit):
            return False
        previous=self.question[0] if self.question else None
        self.hide_question()
        self.clear()
        turns=valid_turns(board)
        if not turns:
            self.turn.config(text='Taşlar doğrulanamadı')
            self.say('Tahtayı görünür tutun veya Taşları düzelt ile işaretleri kontrol edin.',True)
            return False
        observed=infer_transition(previous,board)
        hint=last_move(board,lit)
        if observed and hint and observed!=hint:
            hint=None
        turn,ep=observed or hint or (turns[0] if len(turns)==1 else None,None)
        rights=possible_rights(board)
        targets=() if ep is not None else tuple(t for side in turns if turn is None or turn==side
                                                for t in possible_ep(board,side))
        if turn is not None and not rights and not targets:
            p=Position(board,turn,'',-1 if ep is None else ep).validate()
            self.accept(p,recovered=True)
            return True
        self.question=(board,lit,turn,ep)
        self.show_question(turn,rights,targets)
        self.turn.config(text='Taşlar tanındı')
        self.say('Varsa rok ve geçerken alma haklarını seçip sırayı onaylayın.' if rights or targets
                 else 'Sırayı seçin veya bir sonraki hamleyi bekleyin.')
        return False

    def pause_view(self):
        self.last=self.awaiting=None
        if not self.paused:
            self.hide_question()
            self.paused=True
            self.errors=[]
            self.preview=self.pos.board if self.pos else START
            self.clear()
            self.turn.config(text='Son doğrulanan konum' if self.pos else 'Örnek başlangıç dizilimi')
            self.best.config(text='Tahta bekleniyor')
            self.score.config(text='İzleme otomatik devam edecek.')
            self.say('Tahtayı tekrar görünür yapın.')

    def classify(self,frame):
        if self.general_cache is None or not np.array_equal(frame,self.general_cache[0]):
            raw,errors=predict(frame)
            # A king/queen swap at the opening is not a standard chess position.
            for view in (raw,raw[::-1]):
                changed=[i for i,p in enumerate(view) if p!=START[i]]
                if changed and set(changed)<=set((3,4,59,60)):
                    errors=sorted(set(errors)|{i if view==raw else 63-i for i in changed})
            self.general_cache=(frame,raw,errors)
        raw,errors=self.corrections.apply(frame,*self.general_cache[1:])
        learned=None
        if not errors:
            flip=direction(raw,self.pos) if self.automatic else False
            if flip is None:
                ok,reverse=bool(valid_turns(raw)),bool(valid_turns(raw[::-1]))
                if ok!=reverse:
                    flip=reverse
            if flip is not None:
                board=raw[::-1] if flip else raw
                if valid_turns(board):
                    reader=adapt(frame[::-1] if flip else frame,board)
                    if reader is not None:
                        learned=(reader,flip)
        return raw,errors,learned

    def unknown(self,frame):
        raw,errors,learned=self.classify(frame)
        self.frame=frame
        self.preview=raw
        self.errors=errors
        self.clear()
        if learned:
            self.store_templates(*learned)
            return
        if not errors:
            self.say('Konum doğrulanamadı. Yönü veya taşları kontrol edin.',True)
        else:
            self.say(f'{len(errors)} kare belirsiz. Taşları düzelt ile kontrol edin.',True)

    def scan(self):
        frame=self.capture()
        if frame is None:
            return
        if self.reader is None:
            if self.awaiting is None or not np.array_equal(frame,self.awaiting):
                self.awaiting=frame
                self.paused=False
                self.update_controls()
                return self.say('Taşlar ve tahta yönü inceleniyor…')
            try:
                reader,flip=self.templates(frame)
            except ValueError:
                opening=first_move(frame,self.automatic) or transfer(frame,self.pos,self.automatic)
                if not opening:
                    return self.unknown(frame)
                reader,flip=opening
            self.store_templates(reader,flip)
            if flip:
                frame=frame[::-1]
        if self.cached is not None and np.array_equal(frame,self.cached[0]):
            raw,errors=self.cached[1:]
        else:
            raw,errors=(self.palette_reader or self.reader).read(frame)
            self.cached=(frame,raw,errors)
        if errors:
            previous=self.theme_frame
            self.theme_frame=frame
            if (previous is None or not np.array_equal(previous,frame)) and len(errors)>8:
                self.pause_view()
                return self.say('Tahta görünümü değişti. Sabit görüntü bekleniyor…')
            if previous is not None and np.array_equal(previous,frame) and (
                    self.rejected_theme is None or not np.array_equal(self.rejected_theme,frame)):
                self.rejected_theme=frame
                changed=self.switch_theme(frame)
            else:
                changed=False
            if changed:
                self.rejected_theme=self.theme_frame=self.last=None
                return self.say('Tahta teması tanındı. Konum okunuyor…')
            if len(errors)>8:
                raw,errors,_=self.classify(frame)
                if not errors:
                    return self.unknown(frame)
        else:
            self.theme_frame=None
        raw,errors=self.corrections.apply(frame,raw,list(errors))
        orientation=direction(raw,self.pos) if not errors and self.automatic else False
        if orientation is None:
            normal=bool(valid_turns(raw))
            reversed_ok=bool(valid_turns(raw[::-1]))
            if normal!=reversed_ok:
                orientation=reversed_ok
        if orientation:
            raw=raw[::-1]
            frame=frame[::-1]
            self.rev.set(not self.rev.get())
            self.manual={}
            self.last=None
            self.cached=(frame,raw,[])
            self.update_controls()
        board=list(raw)
        for i,(tile,piece) in self.manual.items():
            if np.mean(abs(frame[i]-tile))<1.2:
                board[i]=piece
                if i in errors:
                    errors.remove(i)
        board=''.join(board)
        lit=(self.palette_reader or self.reader).highlights(frame) if not errors and (not self.pos or self.pos.board!=board) else ()
        # Do not restart a completed analysis when the last move tint fades.
        stable=self.last is not None and self.last[:2]==(board,tuple(errors)) and (
            self.last[2]==lit or (self.pos is not None and board==self.pos.board))
        self.last=(board,tuple(errors),lit)
        if not stable:
            if self.active:
                self.clear()
            return
        if self.paused:
            self.paused=False
            self.update_controls()
        self.frame=frame
        if errors:
            self.hide_question()
            self.errors=errors
            self.preview=board
            self.clear()
            self.turn.config(text='Konum doğrulanmadı')
            return self.say('Belirsiz kareler · '+', '.join(map(name,errors[:7]))+'. Taşları düzelt ile kontrol edin.',True)
        self.preview,self.errors=board,[]
        if orientation is None and (not self.pos or continuation(self.pos,board) is None):
            self.hide_question()
            self.clear()
            self.turn.config(text='Tahta yönü belirsiz')
            return self.say('Oto yön bu konumda belirsiz. Yön düğmesiyle alttaki tarafı seçin.',True)
        if not self.pos or board!=self.pos.board:
            source=self.pos or Position()
            path=continuation(source,board)
            if self.pos and path is None and board!=START:
                opening_path=continuation(Position(),board)
                if opening_path:
                    self.accept(Position())
                    path=opening_path
            if board==START and (not self.pos or path is None):
                self.manual={}
                self.accept(Position())
            elif path:
                if self.pos is None:
                    self.accept(source)
                for move,q in path:
                    self.accept(q,move)
                self.manual={i:v for i,v in self.manual.items() if board[i]==v[1] and np.mean(abs(frame[i]-v[0]))<1.2}
            elif not self.recover(board,lit):
                return
        if self.question:
            self.hide_question()
        if not self.active:
            self.refresh()
            self.accept_turn()
            self.active=True
            if not self.next:
                self.best.config(text='Şah mat' if self.pos.check(self.pos.white) else 'Pat')
                return self.say('Yasal hamle yok.')
            self.best.config(text='Hesaplanıyor…')
            self.say('Stockfish konumu inceliyor…')
            job=(self.token,self.origin,self.history.copy(),self.pos.white)
            self.engine.submit(job)
            if self.comparison_engine:
                self.comparison_engine.submit(job)
        if self.comparison_engine:
            self.read_comparison(board)
            if not self.engine:
                return
        while True:
            try:
                token,result,error=self.engine.results.get_nowait()
            except queue.Empty:
                break
            if token is None and error:
                self.stop()
                return self.say(error,True)
            if token!=self.token:
                continue
            if error:
                self.best.config(text='Sonuç alınamadı')
                return self.say(error,True)
            m,kind,n,depth=result
            if not any(m==v[0] for v in self.next.values()):
                return self.say('Motor hamlesi konumla uyuşmadı.',True)
            if self.comparison_engine:
                self.primary=result
                self.show_comparison(board)
                continue
            piece=NAMES[self.pos.board[index(m[:2])].lower()]
            suffix=' = '+NAMES[m[4]] if len(m)>4 else ''
            self.best.config(text=f'{piece}  {m[:2]} → {m[2:4]}'+suffix)
            value=('Beyaz' if n>0 else 'Siyah')+f' {abs(n)} hamlede mat' if kind=='mate' else f'{n/100:+.2f}'.replace('.',',')+'  (Beyaz)'
            paint(self.canvas,board,self.rev.get(),move=m)
            if not kind:
                self.score.config(text='Bu hamle için puan alınamadı.')
                return self.say('Puan için düşünme süresini artırabilirsiniz.',True)
            if kind in ('≥','≤'):
                value=kind+' '+value
            else:
                self.evaluation(kind,n)
            self.score.config(text=value+'   •   Derinlik '+depth)
            hint='Uzun rok' if piece=='Şah' and m in ('e1c1','e8c8') else 'Kısa rok' if piece=='Şah' and m in ('e1g1','e8g8') else ''
            if self.pos.half>=100:
                hint='50 hamle kuralı için beraberlik hakkını kontrol edin.'
            if not hint and self.recovered:
                hint='Tahtadan tanındı. Önceki tekrarlar ve 50 hamle sayacı bilinmiyor.'
            self.say(hint or ('Beyaz için öneri' if self.pos.white else 'Siyah için öneri'))

    def read_comparison(self,board):
        while True:
            try:
                token,result,error=self.comparison_engine.results.get_nowait()
            except queue.Empty:
                return
            if error:
                self.stop()
                self.say('Tam güç analizi durdu. '+error,True)
                return
            if token==self.token and any(result[0]==m for m,_ in self.next.values()):
                self.comparison=result
                self.show_comparison(board)

    def show_comparison(self,board):
        def describe(result):
            move,kind,score,_=result
            if kind=='mate':
                value=('Beyaz' if score>0 else 'Siyah')+f' mat {abs(score)}'
            elif kind:
                value=(kind+' ' if kind in ('≥','≤') else '')+f'{score/100:+.2f}'.replace('.',',')
            else:
                value='Puan yok'
            promotion='='+NAMES[move[4]] if len(move)>4 else ''
            return f'{move[:2]} → {move[2:4]}{promotion}   {value}'

        self.best.config(text='Tam güç · '+(describe(self.comparison) if self.comparison else 'Hesaplanıyor…'),
                         font=self.font(14,True),fg=FULL_MOVE)
        self.score.config(text='Sınırlı · '+(describe(self.primary) if self.primary else 'Hesaplanıyor…'),
                          fg=LIMITED_MOVE)
        if self.primary and self.comparison:
            paint(self.canvas,board,self.rev.get(),move=self.primary[0],comparison=self.comparison[0])
            if self.comparison[1] in ('cp','mate'):
                self.evaluation(*self.comparison[1:3])
            side='Beyaz' if self.pos.white else 'Siyah'
            same=' İki mod aynı hamleyi seçti.' if self.primary[0]==self.comparison[0] else ''
            self.say(side+' için öneriler. Puanlar beyaz açısından.'+same)

    def accept_turn(self):
        p=self.pos
        self.turn.config(text=('Beyaz' if p.white else 'Siyah')+' oynar   •   Rok '+(p.rights or '–')+
                         '   •   Geçerken '+(name(p.ep) if p.ep!=-1 else '–'))

    def tick(self):
        if self.engine:
            try:
                if not self.engine.thread.is_alive():
                    msg='Motor durdu. Dosyayı kontrol edin.'
                    while not self.engine.results.empty():
                        msg=self.engine.results.get()[2] or msg
                    self.stop()
                    self.say(msg,True)
                else:
                    self.scan()
                    if self.engine and self.target and not self.pending and not self.retry:
                        from pencere import Snapshot
                        self.pending=Snapshot(self.target.read)
            except Exception as exc:
                self.stop()
                self.say('İzleme durdu. '+str(exc),True)
        self.root.after(260,self.tick)

    def help(self):
        self.stop()
        messagebox.showinfo('Kullanım',
            'Tahtayı ayrı bir pencerede gösterip Yapıyı başlat’a basın. En büyük tahta seçilir. Sonraki ile değiştirin veya Tahta seç ile elle belirtin.\n\n'
            'Alt+Tab kullanabilirsiniz. Satranç sekmesini o pencerede açık bırakın. Akış kesilirse öneriler gizlenir. Küçültülen pencere arkada açılmaya çalışılır.\n\n'
            'Taşları düzelt ile belirsiz kareleri seçin. Hafıza bölümünde kayıtlı örnekleri silebilirsiniz. Sıra ve özel haklar bilinmiyorsa onaylayın.\n\n'
            'Puan beyaz açısındandır. İki analiz açıkken yeşil tam güç, kırmızı sınırlı güçtür. Yalnızca motor desteğine izin verilen çalışmalarda kullanın.')

    def edit(self):
        resume=bool(self.engine)
        if self.target:
            self.chosen=self.target.hwnd
        self.stop()
        win=tk.Toplevel(self.root,bg=BG)
        win.transient(self.root)
        if self.topmost:
            win.attributes('-topmost',True)
        win.title('Konumu doğrula')
        win.resizable(False,False)
        win.grab_set()
        board=list(self.preview)
        known=self.pos and self.pos.board==self.preview
        p=self.pos if known else Position(self.preview,True,'')
        side=tk.StringVar(value=('Beyaz' if p.white else 'Siyah') if known else 'Seçin')
        flags={r:tk.BooleanVar(value=r in p.rights) for r in 'KQkq'}
        ep=tk.StringVar(value=name(p.ep) if p.ep!=-1 else '-')
        half=tk.StringVar(value=str(p.half))
        full=tk.StringVar(value=str(p.full))
        text=tk.StringVar()
        piece=tk.StringVar(value='.')
        def row():
            f=ttk.Frame(win)
            f.pack(fill='x',padx=10,pady=3)
            return f
        ttk.Label(row(),text='Taşı seçip önizlemede ilgili kareye tıklayın.').pack()
        c=tk.Canvas(win,width=288,height=288,highlightthickness=0)
        c.pack()
        paint(c,board,self.rev.get(),self.errors)
        for colors,title in [('KQRBNP','Beyaz'),('kqrbnp','Siyah')]:
            f=row()
            ttk.Label(f,text=title,width=6).pack(side='left')
            for key in colors:
                tk.Radiobutton(f,text=NAMES[key.lower()],variable=piece,value=key,indicatoron=False,
                    selectcolor=HOVER,bg=PANEL,fg=INK,activebackground=ACCENT,activeforeground=BG,padx=5).pack(side='left')
        f=row()
        tk.Radiobutton(f,text='Sil',variable=piece,value='.',indicatoron=False,selectcolor=HOVER,bg=PANEL,fg=INK,activebackground=ACCENT,activeforeground=BG,width=6).pack(side='left')
        ttk.Label(f,text='   Sıra ').pack(side='left')
        ttk.Combobox(f,textvariable=side,values=['Beyaz','Siyah'],state='readonly',width=7).pack(side='left')
        ttk.Label(f,text='   Geçerken hedef ').pack(side='left')
        ttk.Entry(f,textvariable=ep,width=4).pack(side='left')
        for title,keys in [('Beyaz rok','KQ'),('Siyah rok','kq')]:
            f=row()
            ttk.Label(f,text=title,width=12).pack(side='left')
            for r,label in zip(keys,['Kısa','Uzun']):
                ttk.Checkbutton(f,text=label,variable=flags[r]).pack(side='left')
        f=row()
        for label,var in [('Yarım hamle ',half),('   Hamle no. ',full)]:
            ttk.Label(f,text=label).pack(side='left')
            ttk.Entry(f,textvariable=var,width=6).pack(side='left')
        ttk.Label(row(),text='FEN yapıştırdıktan sonra Yükle’ye basın.').pack(anchor='w')
        f=row()
        entry=ttk.Entry(f,textvariable=text,width=45)
        entry.pack(side='left',fill='x',expand=True)
        def values():
            if side.get() not in ('Beyaz','Siyah'):
                raise ValueError('Hamle sırasını seçin.')
            if not half.get().isdigit() or not full.get().isdigit():
                raise ValueError('Sayaçlar sayı olmalı.')
            return Position(''.join(board),side.get()=='Beyaz',''.join(r for r in flags if flags[r].get()),
                       -1 if ep.get().strip() in ('','-') else index(ep.get().strip()),int(half.get()),int(full.get())).validate()
        def click(e):
            i=e.y//36*8+e.x//36
            if 0<=i<64:
                board[63-i if self.rev.get() else i]=piece.get()
                paint(c,board,self.rev.get())
        c.bind('<Button-1>',click)
        def load():
            try:
                q=Position.parse(text.get())
                board[:]=q.board
                side.set('Beyaz' if q.white else 'Siyah')
                for r in flags:
                    flags[r].set(r in q.rights)
                ep.set(name(q.ep) if q.ep!=-1 else '-')
                half.set(str(q.half))
                full.set(str(q.full))
                paint(c,board,self.rev.get())
                text.set('')
            except ValueError as exc:
                messagebox.showerror('FEN hatası',str(exc),parent=win)
        ttk.Button(f,text='Yükle',command=load).pack(side='left')
        def apply():
            try:
                if text.get().strip():
                    raise ValueError('Önce FEN için Yükle’ye basın.')
                q=values()
                if self.frame is not None and self.reader:
                    raw,errors=self.reader.read(self.frame)
                    changed=[i for i in range(64) if raw[i]!=board[i] or i in errors]
                    if len(changed)>8:
                        raise ValueError('Çok fazla fark var. Tahtayı görünür tutun, yönü ve kalibrasyonu kontrol edin.')
                    self.manual={i:(self.frame[i].copy(),board[i]) for i in changed}
                self.accept(q)
                if self.target:
                    self.chosen=self.target.hwnd
                self.keep_position=True
                win.destroy()
                if resume:
                    self.start()
                else:
                    self.say('Konum kaydedildi. Devam etmek için Yapıyı başlat’a basın.')
            except ValueError as exc:
                messagebox.showerror('Konumu kontrol edin',str(exc),parent=win)
        def copy():
            try:
                win.clipboard_clear()
                win.clipboard_append(values().fen())
            except ValueError as exc:
                messagebox.showerror('Konumu kontrol edin',str(exc),parent=win)
        f=row()
        ttk.Button(f,text='FEN kopyala',command=copy).pack(side='left')
        ttk.Button(f,text='Onayla',command=apply,style='Go.TButton').pack(side='right')
        ttk.Button(f,text='İptal',command=win.destroy).pack(side='right')
        self.window_theme(win)


if __name__=='__main__':
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Yapi.Satranc.Windows')
    except (AttributeError,OSError):
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        USER.SetProcessDPIAware()
    root=tk.Tk()
    App(root)
    root.mainloop()
