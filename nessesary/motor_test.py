"""Exercise the packaged engines and the settings window without board capture."""
import os, tempfile, runpy, json, tkinter as tk
from pathlib import Path
from unittest.mock import patch
from konum import Position
from motor import Engine,Settings,PORTABLE
import motorlar

def controls(w):
    for c in w.winfo_children():
        yield c
        yield from controls(c)

def check_engines():
    p=Position()
    for choice in [str(PORTABLE),*motorlar.YAPI]:
        for mode in ('full','skill','elo'):
            e=Engine(choice,Settings(ms=250,mode=mode,skill=10,elo=1550,threads=2))
            try:
                e.submit((1,p.fen(),[],True))
                token,result,error=e.results.get(timeout=25)
                assert not error and token==1 and result[0] in dict(p.moves()),(choice,mode,error,result)
                print(motorlar.title(choice,PORTABLE),mode,result[0],flush=True)
            finally:
                e.close()

def check_dialog():
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,YAPI_EXE_DATA=tmp):
        app=runpy.run_path(str(Path(__file__).with_name('ekran.pyw')))['App']
        previous=str(PORTABLE)
        for choice in [*motorlar.YAPI,str(PORTABLE)]:
            root=tk.Tk()
            root.withdraw()
            a=app(root)
            try:
                assert a.path==previous
                a.settings_dialog()
                win=next(c for c in root.winfo_children() if isinstance(c,tk.Toplevel))
                win.withdraw()
                bs={c['text']:c for c in controls(win) if isinstance(c,tk.Button)}
                for key in [str(PORTABLE),*motorlar.YAPI]:
                    assert motorlar.title(key,PORTABLE) in bs
                bs[motorlar.title(choice,PORTABLE)].invoke()
                bs['Kaydet'].invoke()
                assert a.path==choice and motorlar.title(choice,PORTABLE) in a.mode_label['text']
                assert json.loads((Path(tmp)/'ayarlar.json').read_text())['path']==('' if choice==str(PORTABLE) else choice)
                previous=choice
            finally:
                a.exit()
    print('Settings OK')

if __name__=='__main__':
    check_dialog()
    check_engines()
