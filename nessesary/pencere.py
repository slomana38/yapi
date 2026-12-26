"""One-shot Windows window snapshots. No persistent capture session."""
import ctypes as c
from ctypes import wintypes as w
from time import monotonic
from threading import Thread
from queue import SimpleQueue
from PIL import ImageGrab
from alan import boards, _check

u=c.windll.user32
for fn in (u.WindowFromPoint,u.GetAncestor,u.GetForegroundWindow):
    fn.restype=w.HWND
u.WindowFromPoint.argtypes=[w.POINT]
u.GetAncestor.argtypes=[w.HWND,w.UINT]
u.GetWindowRect.argtypes=[w.HWND,c.POINTER(w.RECT)]
u.SetWindowPos.argtypes=[w.HWND,w.HWND,c.c_int,c.c_int,c.c_int,c.c_int,w.UINT]

def owner(x,y):
    return u.GetAncestor(u.WindowFromPoint(w.POINT(x,y)),2)

def rect(hwnd):
    r=w.RECT()
    origin=w.POINT()
    if not u.GetClientRect(w.HWND(hwnd),c.byref(r)) or not u.ClientToScreen(w.HWND(hwnd),c.byref(origin)):
        raise OSError('Pencere kapandı.')
    return origin.x,origin.y,origin.x+r.right,origin.y+r.bottom

def offset(box,x,y):
    a,b,d,e=box
    return a+x,b+y,d+x,e+y

def pid(hwnd):
    value=w.DWORD()
    u.GetWindowThreadProcessId(w.HWND(hwnd),c.byref(value))
    return value.value

class Target:
    def __init__(self,box,hwnd=None):
        x,y,r,b=box
        self.hwnd=hwnd or owner((x+r)//2,(y+b)//2)
        if not self.hwnd:
            raise OSError('Pencere bulunamadı.')
        self.pid=pid(self.hwnd)
        l,t,right,bottom=rect(self.hwnd)
        self.local=offset(box,-l,-t)
        self.size=(right-l,bottom-t)
        self.restored=False
        self.retry=0
        self.reason='Tahta bekleniyor.'
        self.closed=False

    def read(self):
        h=self.hwnd
        if self.closed or not self.pid or pid(h)!=self.pid or not u.IsWindowVisible(w.HWND(h)):
            self.reason='Pencere kapandı. Tahtayı yeniden seçin.'
            return
        if u.IsIconic(w.HWND(h)):
            self.reason='Pencere küçültüldü. Görüntü bekleniyor.'
            if not self.restored and not self.closed:
                self.restored=True
                # Some window managers (including Tk) force activation on restore.
                # Only attempt a non-activating restore on supported window types.
                cls=c.create_unicode_buffer(128)
                u.GetClassNameW(w.HWND(h),cls,len(cls))
                if cls.value in ('Chrome_WidgetWin_1','MozillaWindowClass','Static','STATIC'):
                    u.ShowWindow(w.HWND(h),4)  # SW_SHOWNOACTIVATE
                    u.SetWindowPos(h,1,0,0,0,0,0x13)  # bottom, no activate
            return
        self.restored=False
        l,t,r,b=rect(h)
        if min(r-l,b-t)<230 or (r-l)*(b-t)>40000000:
            return
        with render_client(h) as im:
            if self.closed or rect(h)!=(l,t,r,b) or u.IsIconic(w.HWND(h)):
                return
            box=self.local
            crop=im.crop(box)
            if not _check(crop,(0,0,*crop.size)):
                crop.close()
                self.reason='Tahta görünmüyor. Satranç sekmesini kontrol edin.'
                if (r-l,b-t)==self.size or monotonic()<self.retry:
                    return
                self.retry=monotonic()+1.5
                found=boards(im)
                if len(found)!=1:
                    if found:
                        self.reason='Birden fazla tahta bulundu. Tahta seç ile doğrulayın.'
                    return
                self.local=box=found[0]
                crop=im.crop(box)
            self.size=(r-l,b-t)
            return crop,offset(box,l,t)

def discover():
    shot=ImageGrab.grab(all_screens=True)
    x,y=(u.GetSystemMetrics(i) for i in (76,77))
    targets=[]
    for box in boards(shot):
        try:
            targets.append(Target(offset(box,x,y)))
        except OSError:
            continue
    return targets

class Snapshot:
    """Never wait for an unresponsive foreign window on the Tk thread."""
    def __init__(self,fn):
        self.q=SimpleQueue()
        self.start=monotonic()
        def work():
            try:
                result=fn()
            except Exception as exc:
                result=exc
            self.q.put(result)
        self.thread=Thread(target=work,daemon=True)
        self.thread.start()


def render_client(hwnd):
    """Request composited GPU content (PW_RENDERFULLCONTENT | PW_CLIENTONLY)."""
    from PIL import Image
    g=c.windll.gdi32
    l,t,r,b=rect(hwnd)
    width,height=r-l,b-t
    if min(width,height)<1 or width*height>40000000:
        raise OSError('Geçersiz pencere boyutu.')
    u.GetDC.restype=g.CreateCompatibleDC.restype=g.CreateCompatibleBitmap.restype=g.SelectObject.restype=c.c_void_p
    src=c.c_void_p(u.GetDC(w.HWND(hwnd)))
    dc=c.c_void_p(g.CreateCompatibleDC(src))
    bitmap=c.c_void_p(g.CreateCompatibleBitmap(src,width,height))
    old=None
    try:
        if not (dc and bitmap and src):
            raise OSError('Görüntü belleği ayrılamadı.')
        old=c.c_void_p(g.SelectObject(dc,bitmap))
        if not u.PrintWindow(w.HWND(hwnd),dc,3):
            raise OSError('Pencere görüntüsü alınamadı.')
        g.SelectObject(dc,old)
        old=None
        info=(w.DWORD*10)(40,width,-height,(32<<16)|1)
        pixels=c.create_string_buffer(width*height*4)
        if g.GetDIBits(dc,bitmap,0,height,pixels,c.byref(info),0)!=height:
            raise OSError('Görüntü okunamadı.')
        return Image.frombytes('RGB',(width,height),pixels,'raw','BGRX')
    finally:
        if old:
            g.SelectObject(dc,old)
        if bitmap:
            g.DeleteObject(bitmap)
        if dc:
            g.DeleteDC(dc)
        if src:
            u.ReleaseDC(w.HWND(hwnd),src)

